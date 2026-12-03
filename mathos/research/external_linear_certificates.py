"""Data-only external rational linear solver certificates.

For A*x <= b over Q, validate exact feasible points or Farkas
multipliers. A solver's status, floating-point estimate or timeout is
never proof. No arbitrary solver executable or input code is run.
"""
from fractions import Fraction
from math import lcm
import json
import re

from remetheon.memory.theorem_memory import _digest, _json, _contract, MATHLIB_PROFILE, ReplayFailure
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_Q=re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")


def _q(value):
    if type(value) is not str or not _Q.fullmatch(value):
        raise ValueError("expected exact rational string")
    x=Fraction(value)
    if str(x)!=value:
        raise ValueError("noncanonical rational")
    return x


def _vector(values,size):
    if type(values) is not list or len(values)!=size:
        raise ValueError("wrong vector length")
    charge_work(size+1)
    return [_q(v) for v in values]


def problem(variables,rows):
    """Each row is {"a":[canonical rational strings],"b":string}."""
    if type(variables) is not int or variables<0 or type(rows) is not list:
        raise ValueError("invalid linear system")
    for row in rows:
        if type(row) is not dict or set(row)!={"a","b"}:
            raise ValueError("invalid inequality")
        _vector(row["a"],variables)
        _q(row["b"])
    return json.loads(_json({"version":"rational-linear-system/v1","variables":variables,"rows":rows}))


def _read(system):
    if type(system) is not dict or set(system)!={"version","variables","rows"}:
        raise ValueError("invalid system")
    if _json(problem(system["variables"],system["rows"]))!=_json(system):
        raise ValueError("unsupported system version")
    n=system["variables"]
    return n,[(_vector(r["a"],n),_q(r["b"])) for r in system["rows"]]


def certificate(system,decision,values):
    n,rows=_read(system)
    if decision=="sat":
        _vector(values,n)
    elif decision=="unsat":
        _vector(values,len(rows))
    else:
        raise ValueError("unknown is not a certificate")
    return json.loads(_json({"version":"external-linear-certificate/v1",
                             "problem":_digest(system),"decision":decision,"values":values}))


def _check(system,item):
    n,rows=_read(system)
    if type(item) is not dict or set(item)!={"version","problem","decision","values"}:
        raise ValueError("invalid certificate")
    if _json(certificate(system,item["decision"],item["values"]))!=_json(item):
        raise ValueError("certificate binding mismatch")
    if item["decision"]=="sat":
        x=_vector(item["values"],n)
        for a,b in rows:
            charge_work(n+1)
            if sum((v*w for v,w in zip(a,x)),Fraction(0))>b:
                raise ValueError("infeasible point")
    else:
        weights=_vector(item["values"],len(rows))
        if any(w<0 for w in weights):
            raise ValueError("negative Farkas multiplier")
        charge_work(len(rows)*(n+1)+1)
        for j in range(n):
            if sum((w*a[j] for w,(a,b) in zip(weights,rows)),Fraction(0)):
                raise ValueError("Farkas coefficient does not cancel")
        if sum((w*b for w,(a,b) in zip(weights,rows)),Fraction(0))>=0:
            raise ValueError("Farkas bound is not strictly negative")
    return item["decision"]


def verify(system,item,*,work_cap):
    """Return replayed decision only after independent exact arithmetic."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            decision=_check(system,item)
            result={"status":"certificate_checked","decision":decision,
                    "assurance":"exact_rational_replay_not_kernel",
                    "problem":_digest(system),"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","decision":"unknown","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,ArithmeticError) as exc:
            result={"status":"rejected","decision":"unknown","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _smt_number(q):
    a=str(abs(q.numerator))
    expr=a if q.denominator==1 else f"(/ {a} {q.denominator})"
    return expr if q>=0 else f"(- {expr})"


def smtlib(system):
    """Export generated QF_LRA input, with no user-controlled SMT symbols."""
    n,rows=_read(system)
    lines=["(set-logic QF_LRA)"]
    lines.extend(f"(declare-fun x{i} () Real)" for i in range(n))
    for a,b in rows:
        terms=[f"(* {_smt_number(c)} x{i})" for i,c in enumerate(a) if c]
        expr="0" if not terms else terms[0] if len(terms)==1 else "(+ "+" ".join(terms)+")"
        lines.append(f"(assert (<= {expr} {_smt_number(b)}))")
    return "\n".join(lines+["(check-sat)"])+"\n"



def z3_candidate(system,*,timeout_ms):
    """Optional exact Z3 producer; its output is untrusted candidate data.

    For an infeasible primal, ask a second solver for nonnegative
    multipliers with A^T*y=0 and b^T*y<=-1. The negative bound is a
    normalization of the Farkas certificate, not an extra primal assumption.
    Timeout is per solver call, not a total wall-clock or memory ceiling.
    """
    if type(timeout_ms) is not int or timeout_ms<=0:
        raise ValueError("positive solver timeout required")
    n,rows=_read(system)
    try:
        import z3
    except ImportError:
        return {"status":"unavailable","decision":"unknown","reason":"z3_missing"}
    def number(q):
        return z3.RealVal(str(q))
    def dot(a,x):
        return z3.Sum([number(c)*v for c,v in zip(a,x)]) if a else z3.RealVal(0)
    def exact(model,variables):
        values=[]
        for v in variables:
            value=model.eval(v,model_completion=True)
            if not z3.is_rational_value(value):
                raise ValueError("nonrational external model")
            values.append(str(Fraction(value.numerator_as_long(),value.denominator_as_long())))
        return values
    try:
        primal=z3.Solver()
        primal.set(timeout=timeout_ms)
        x=[z3.Real(f"x{i}") for i in range(n)]
        primal.add(*[dot(a,x)<=number(b) for a,b in rows])
        status=primal.check()
        if status==z3.sat:
            item=certificate(system,"sat",exact(primal.model(),x))
        elif status==z3.unsat:
            dual=z3.Solver()
            dual.set(timeout=timeout_ms)
            y=[z3.Real(f"y{i}") for i in range(len(rows))]
            dual.add(*[v>=0 for v in y])
            dual.add(*[dot([a[j] for a,b in rows],y)==0 for j in range(n)])
            dual.add(dot([b for a,b in rows],y)<=-1)
            if dual.check()!=z3.sat:
                return {"status":"unresolved","decision":"unknown","reason":"no_exact_dual"}
            item=certificate(system,"unsat",exact(dual.model(),y))
        else:
            return {"status":"unresolved","decision":"unknown","reason":"solver_unknown"}
        return {"status":"candidate","decision":item["decision"],"certificate":item,
                "solver":"z3","solver_version":z3.get_version_string()}
    except (ValueError,ArithmeticError,z3.Z3Exception) as exc:
        return {"status":"unresolved","decision":"unknown","reason":type(exc).__name__}


def _graph(system,item):
    from mathos.research.rational_operator_trace import _RationalGraph
    decision=_check(system,item)
    n,rows=_read(system)
    g=_RationalGraph(n if decision=="unsat" else 0)
    x=g.variables if decision=="unsat" else [g.rational(v) for v in _vector(item["values"],n)]
    constraints=[]
    for a,b in rows:
        # Clear positive denominators to give Lean integer coefficients.
        d=lcm(*(q.denominator for q in [*a,b]))
        left=g.sum([g.mul(g.integer(int(c*d)),v) for c,v in zip(a,x) if c])
        constraints.append(g.binary("LE.le",left,g.integer(int(b*d))))
    if decision=="sat":
        root=g.const("True")
        for condition in reversed(constraints):
            root=g.emit("and",left=condition,right=root)
        strategy="normalize_numbers"
    else:
        root=g.const("False")
        for condition in reversed(constraints):
            root=g.emit("arrow",left=condition,right=root)
        for i in reversed(range(n)):
            root=g.emit("forall",binder=i,domain=g.typ,body=root)
        strategy="linear_arithmetic"
    return g.finish(root),strategy


def prove(memory,system,item,*,work_cap,check_cap):
    """Optional exact Lean proof of the supplied point or infeasibility.

    The external certificate is independently checked first. Lean uses
    reviewed tactics on the exact denominator-cleared system, not solver
    text. This does not prove correctness of the Python decoder.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            graph,strategy=_graph(system,item)
            expected=_contract(MATHLIB_PROFILE,graph)
            rid=memory.admit(graph,{"kind":"strategy","strategy":strategy},profile=MATHLIB_PROFILE)
            checked=memory.replay(rid)
            if (checked["record"]["graph"]!=graph or
                checked["record"]["profile"]!=MATHLIB_PROFILE or
                checked["evidence"].get("status")!="kernel_checked" or
                any(checked["evidence"].get(k)!=v for k,v in expected.items())):
                raise ValueError("exact linear goal mismatch")
            result={"status":"kernel_checked_linear_goal","proof":rid,"goal":expected["id"],
                    "decision":item["decision"],"problem":_digest(system),
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","decision":"unknown","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","decision":"unknown","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,KeyError,TypeError,ArithmeticError) as exc:
            result={"status":"rejected","decision":"unknown","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def main(argv=None):
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("system",type=Path)
    p.add_argument("--certificate",type=Path)
    p.add_argument("--z3-timeout-ms",type=int,help="produce and independently replay an exact Z3 candidate")
    p.add_argument("--work-cap",type=int,default=100000)
    args=p.parse_args(argv)
    system=json.loads(args.system.read_text(encoding="utf-8"))
    if args.z3_timeout_ms is not None:
        if args.certificate is not None:
            p.error("choose certificate replay or Z3 production")
        candidate=z3_candidate(system,timeout_ms=args.z3_timeout_ms)
        result=verify(system,candidate["certificate"],work_cap=args.work_cap) if candidate["status"]=="candidate" else None
        print(json.dumps({"candidate":candidate,"replay":result},indent=2,sort_keys=True))
        return int(result is None or result["status"]!="certificate_checked")
    if args.certificate is None:
        print(smtlib(system),end="")
        return 0
    item=json.loads(args.certificate.read_text(encoding="utf-8"))
    result=verify(system,item,work_cap=args.work_cap)
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]!="certificate_checked")


if __name__=="__main__":
    raise SystemExit(main())
