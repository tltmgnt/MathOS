"""Exact counterinstances and descriptive confidence evaluation (R23).

The supported language is the existing natural-number polynomial DAG
with equality/order and conjunctive premises. A finite test passing is
never proof. A counterexample must satisfy every premise and falsify
the conclusion. Confidence is a declared forecast, not assurance.
"""
from fractions import Fraction
import json

from remetheon.memory.theorem_memory import _digest, _json, _contract, INIT_PROFILE, ReplayFailure
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import certify, verify
from remetheon.proof_analysis.research_cost import limit_discovery_cost, charge_work
from remetheon.proof_analysis.tga_engine import ResourceLimitError

SCALE=10000
BIN_COUNT=10
THRESHOLDS=(5000,7500,9000,9500,10000)


def require(ok,message):
    if not ok:
        raise ValueError(message)


def _seal(body):
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def _law(u,c):
    return nat._law(nat._read(u),c)


def counterexample(u,c,assignment):
    """Canonical witness, derived from exact arithmetic, with all guards."""
    u=nat._read(u)
    c=_law(u,c)
    values=nat.values(u,assignment)
    require(all(nat.holds(r,values) for r in c["premises"])
            and not nat.holds(c["conclusion"],values),"not a counterexample")
    return _seal({"version":"nat-law-counterexample/v1","universe":_digest(u),
                  "law":_digest(c),"assignment":[format(x,"x") for x in assignment],
                  "premise_values":[[format(values[a],"x"),format(values[b],"x")]
                                    for _,a,b in c["premises"]],
                  "conclusion_values":[format(values[x],"x") for x in c["conclusion"][1:]]})


def verify_counterexample(u,c,witness):
    try:
        require(type(witness) is dict and type(witness.get("assignment")) is list,
                "invalid witness")
        xs=[int(x,16) for x in witness["assignment"]]
        return _json(counterexample(u,c,xs))==_json(witness)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def prove_counterinstance(memory,u,c,witness,*,work_cap,check_cap):
    """Check the negation of the closed instance, not arbitrary quantified negation."""
    if not verify_counterexample(u,c,witness):
        raise ValueError("invalid counterexample")
    xs=[int(x,16) for x in witness["assignment"]]
    goal=nat.graph(u,c,assignment=xs,negate=True,profile=INIT_PROFILE)
    expected=_contract(INIT_PROFILE,goal)
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            charge_work(1)
            rid=memory.admit(goal,{"kind":"strategy","strategy":"decide"},profile=INIT_PROFILE)
            checked=memory.replay(rid)
            require(checked["record"]["graph"]==goal and
                    checked["record"]["profile"]==INIT_PROFILE and
                    checked["evidence"].get("status")=="kernel_checked" and
                    all(checked["evidence"].get(k)==v for k,v in expected.items()),
                    "exact counterinstance replay mismatch")
            result={"status":"kernel_checked_counterinstance","proof":rid,"goal":expected["id"]}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown"))}
        except ValueError as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _label(row):
    """Known truth only from exact symbolic identity or valid counterexample."""
    u=nat._read(row["universe"])
    c=_law(u,row["law"])
    ref=row["reference"]
    if ref["kind"]=="counterexample":
        require(verify_counterexample(u,c,ref["certificate"]),"invalid reference counterexample")
        return False
    if ref["kind"]=="polynomial_identity":
        op,a,b=c["conclusion"]
        cert=ref["certificate"]
        require(op=="eq" and not c["premises"] and cert.get("status")=="identity"
                and verify(u,a,b,cert),"invalid reference identity")
        return True
    require(ref=={"kind":"unresolved"},"unknown reference kind")
    return None


def freeze(rows):
    """Content-bind exact laws and reference certificates; no invented labels."""
    require(type(rows) is list and bool(rows),"empty calibration corpus")
    ids,claims=set(),set()
    for row in rows:
        require(type(row) is dict and set(row)=={"id","universe","law","reference"}
                and type(row["id"]) is str and row["id"].strip(),"invalid calibration row")
        target=_digest({"universe":row["universe"],"law":row["law"]})
        require(row["id"] not in ids and target not in claims,"duplicate case or law")
        ids.add(row["id"]);claims.add(target)
        ref=row["reference"]
        require(type(ref) is dict and
                (set(ref)=={"kind","certificate"} or ref=={"kind":"unresolved"}),
                "invalid reference fields")
        _label(row)
    return _seal({"version":"mathos-calibration-corpus/v1","scope":"symbolic_nat_laws",
                  "independent_held_out_verified":False,"rows":rows})


def _fraction(x):
    if x is None:
        return None
    return [str(x.numerator),str(x.denominator)]


def evaluate(corpus,submission):
    """Brier score and reliability use only known labels with forecasts.

    Coverage, abstention, unknown labels and missing cases are reported
    separately so selective forecasts cannot silently shrink denominators.
    Confidence is probability that the law is true, in basis points.
    """
    require(type(corpus) is dict and _json(corpus)==_json(freeze(corpus["rows"])),
            "corpus identity mismatch")
    require(type(submission) is dict and set(submission)==
            {"version","corpus","system","forecasts"} and
            submission["version"]=="mathos-calibration-forecasts/v1" and
            submission["corpus"]==corpus["id"] and type(submission["system"]) is str
            and submission["system"].strip() and type(submission["forecasts"]) is dict,
            "invalid forecasts")
    forecasts=submission["forecasts"]
    require(set(forecasts)<={r["id"] for r in corpus["rows"]},"unknown case")
    require(all(v is None or type(v) is int and 0<=v<=SCALE for v in forecasts.values()),
            "invalid probability")
    events=[]
    for r in corpus["rows"]:
        label=_label(r)
        p=forecasts.get(r["id"])
        status="missing" if r["id"] not in forecasts else "abstained" if p is None else "forecast"
        events.append({"id":r["id"],"reference_truth":label,"probability_bp":p,"status":status})
    known=[e for e in events if e["reference_truth"] is not None]
    scored=[e for e in known if e["status"]=="forecast"]
    n=len(scored)
    brier=(sum((Fraction(e["probability_bp"],SCALE)-int(e["reference_truth"]))**2
               for e in scored)/n) if n else None
    bins=[]
    ece=Fraction(0)
    for i in range(BIN_COUNT):
        chosen=[e for e in scored if min(BIN_COUNT-1,e["probability_bp"]*BIN_COUNT//SCALE)==i]
        k=len(chosen)
        if k:
            mean=Fraction(sum(e["probability_bp"] for e in chosen),k*SCALE)
            observed=Fraction(sum(e["reference_truth"] for e in chosen),k)
            ece+=Fraction(k,n)*abs(mean-observed)
        else:
            mean=observed=None
        bins.append({"bin":i,"count":k,"mean_probability":_fraction(mean),
                     "observed_true_fraction":_fraction(observed)})
    selective=[]
    for threshold in THRESHOLDS:
        selected=[e for e in scored if max(e["probability_bp"],SCALE-e["probability_bp"])>=threshold]
        wrong=sum((e["probability_bp"]>=SCALE//2)!=e["reference_truth"] for e in selected)
        selective.append({"threshold_bp":threshold,"selected":len(selected),
                          "known_total":len(known),"wrong":wrong,
                          "risk":_fraction(Fraction(wrong,len(selected)) if selected else None)})
    return _seal({"version":"mathos-calibration-report/v1","corpus":corpus["id"],
                  "submission":_digest(submission),"total":len(events),"known":len(known),
                  "unknown":len(events)-len(known),"scored":n,
                  "known_coverage":_fraction(Fraction(n,len(known)) if known else None),
                  "missing":sum(e["status"]=="missing" for e in events),
                  "abstained":sum(e["status"]=="abstained" for e in events),
                  "unscored_unknown_forecasts":sum(e["reference_truth"] is None and e["status"]=="forecast"
                                                   for e in events),
                  "brier":_fraction(brier),"ece":_fraction(ece if n else None),
                  "reliability_bins":bins,"selective_risk":selective,"events":events,
                  "scope":"descriptive symbolic reference evaluation, not independent calibration"})


def pilot():
    """Visible controls: exact identities, counterinstances and unresolved law."""
    u=nat.universe(1,[{"op":"var","index":0},{"op":"nat","value":0},
        {"op":"nat","value":1},{"op":"add","left":0,"right":1},
        {"op":"add","left":1,"right":0},{"op":"mul","left":0,"right":0},
        {"op":"mul","left":0,"right":2}])
    rows=[]
    for ident,relation,guards,assignment in (
        ("commute",["eq",3,4],[],None),
        ("unit",["eq",0,6],[],None),
        ("square",["eq",0,5],[],[2]),
        ("increase",["le",5,0],[],[2]),
        ("guarded",["eq",0,5],[["le",2,0]],[2]),
        ("unknown",["le",0,5],[],None),
    ):
        c=nat.law(u,relation,guards)
        if assignment is not None:
            ref={"kind":"counterexample","certificate":counterexample(u,c,assignment)}
        elif relation[0]=="eq":
            ref={"kind":"polynomial_identity","certificate":certify(u,*c["conclusion"][1:])}
        else:
            ref={"kind":"unresolved"}
        rows.append({"id":ident,"universe":u,"law":c,"reference":ref})
    return freeze(rows)


def main(argv=None):
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("pilot")
    score=sub.add_parser("score")
    score.add_argument("--corpus",type=Path,required=True)
    score.add_argument("--submission",type=Path,required=True)
    args=p.parse_args(argv)
    if args.command=="pilot":
        result=pilot()
    else:
        result=evaluate(json.loads(args.corpus.read_text(encoding="utf-8")),
                        json.loads(args.submission.read_text(encoding="utf-8")))
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
