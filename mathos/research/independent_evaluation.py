"""Evaluator-owned commitments and independent reproduction handoff.

A commitment binds a private corpus and a selected checkout. It cannot
prove independence, novelty, secrecy, or when a commitment was published.
Formal cases evaluate exact proof packets, not autonomous proof discovery.
"""
import json
import re
import platform
from remetheon.memory.theorem_memory import _contract, _digest, _json
from mathos.research.kernel_replay_packet import validate_packet, replay_packet
from mathos.research.lab_evaluation import ARMS, DOMAINS, freeze, run

_SHA=re.compile(r"[0-9a-f]{40}")
_HASH=re.compile(r"[0-9a-f]{64}")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def _text(x):
    return type(x) is str and bool(x.strip())


def _seal(body):
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def _validate_seal(value,version):
    require(type(value) is dict and value.get("version")==version
            and type(value.get("id")) is str and
            _digest({k:v for k,v in value.items() if k!="id"})==value["id"],
            "invalid sealed identity")


def validate_corpus(corpus):
    require(type(corpus) is dict and set(corpus)=={"version","evaluator","cases"}
            and corpus["version"]=="mathos-formal-evaluation-corpus/v1"
            and _text(corpus["evaluator"]) and type(corpus["cases"]) is list
            and bool(corpus["cases"]),"invalid formal corpus")
    seen,goals,domains=set(),set(),set()
    for case in corpus["cases"]:
        require(type(case) is dict and set(case)=={"id","domain","profile","graph","provenance","scope"}
                and _text(case["id"]) and case["domain"] in DOMAINS
                and _text(case["provenance"]) and _text(case["scope"]),"invalid formal case")
        target=_contract(case["profile"],case["graph"])["id"]
        require(case["id"] not in seen and target not in goals,"duplicate formal case or goal")
        seen.add(case["id"]);goals.add(target);domains.add(case["domain"])
    require(domains==DOMAINS,"formal corpus must cover all seven domains")
    return corpus


def commit_corpus(corpus,*,salt,source_sha,registration,work_cap,check_cap):
    """Use evaluator-generated secret 256-bit salt; publish only commitment."""
    validate_corpus(corpus)
    require(type(salt) is str and _HASH.fullmatch(salt),"expected 256-bit hex salt")
    require(type(source_sha) is str and _SHA.fullmatch(source_sha)
            and _text(registration),"invalid declared source or registration")
    require(all(type(v) is int and v>0 for v in (work_cap,check_cap)),
            "invalid evaluation allowances")
    return _seal({"version":"mathos-formal-evaluation-commitment/v1",
                  "corpus_commitment":_digest({"salt":salt,"corpus":corpus}),
                  "case_count":len(corpus["cases"]),"source_sha":source_sha,
                  "registration":registration,"work_cap":work_cap,"check_cap":check_cap})


def reveal(commitment,corpus,*,salt):
    _validate_seal(commitment,"mathos-formal-evaluation-commitment/v1")
    expected=commit_corpus(corpus,salt=salt,source_sha=commitment["source_sha"],
                          registration=commitment["registration"],
                          work_cap=commitment["work_cap"],check_cap=commitment["check_cap"])
    require(_json(expected)==_json(commitment),"corpus reveal does not match commitment")
    return corpus


def challenges(commitment,corpus,*,salt):
    reveal(commitment,corpus,salt=salt)
    return {"version":"mathos-formal-challenges/v1","commitment":commitment["id"],
            "cases":[{k:c[k] for k in ("id","domain","profile","graph")}
                     for c in corpus["cases"]]}


def evaluate_packets(memory,commitment,corpus,submission,*,salt):
    """Retain every case, including missing and invalid exact proof packets.

    The supplied memory is a trusted verifier, not a candidate-owned checker.
    Per-case allowances bound instrumented work/checks only.
    """
    reveal(commitment,corpus,salt=salt)
    require(type(submission) is dict and set(submission)==
            {"version","commitment","system","packets"} and
            submission["version"]=="mathos-formal-submission/v1"
            and submission["commitment"]==commitment["id"] and _text(submission["system"])
            and type(submission["packets"]) is dict,"invalid formal submission")
    ids={c["id"] for c in corpus["cases"]}
    require(set(submission["packets"])<=ids,"unregistered case")
    events=[]
    for c in corpus["cases"]:
        target=_contract(c["profile"],c["graph"])
        event={"case":c["id"],"domain":c["domain"],"goal":target["id"]}
        packet=submission["packets"].get(c["id"])
        if packet is None:
            result={"status":"missing"}
        else:
            try:
                validate_packet(packet)
                root=packet["records"][-1]["body"]
                require(packet["declared_source_sha"]==commitment["source_sha"]
                        and root["profile"]==c["profile"]
                        and _json(root["graph"])==_json(c["graph"]),
                        "packet does not target the frozen goal and source")
                result=replay_packet(memory,packet,work_cap=commitment["work_cap"],
                                     check_cap=commitment["check_cap"])
            except (ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
                result={"status":"rejected","reason":str(exc)}
        events.append({**event,"result":result,
                       "proved":result["status"]=="kernel_packet_replayed"})
    return _seal({"version":"mathos-formal-evaluation-report/v1","commitment":commitment["id"],
                  "submission":_digest(submission),"declared_evaluator":corpus["evaluator"],
                  "source_sha":commitment["source_sha"],"total":len(events),
                  "proved":sum(e["proved"] for e in events),"events":events,
                  "environment":{"python":platform.python_version(),"platform":platform.platform()},
                  "independence_authenticated":False,"registration_authenticated":False,
                  "scope":"exact proof packet replay, not proof-search effectiveness"})


def _validate_lab_report(frozen,rows,report):
    """Recompute all report aggregates from recorded events, without replay."""
    _validate_seal(report,"mathos-lab-report/v1")
    events=report["events"]
    require(type(events) is list and len(events)==2*len(rows),"incomplete lab report")
    index=iter(events)
    def stored(body,arm,budget,sha):
        event=next(index)
        require(event["arm"]==arm,"wrong arm order")
        result=event["result"]
        require(type(result) is dict and result.get("status") in
                ("resolved","inconclusive","rejected","deferred","unavailable","timeout","error")
                and "observation" in result and type(result.get("elapsed_wall_ns")) is int
                and result["elapsed_wall_ns"]>=0,"invalid recorded result")
        return result
    rebuilt=run(frozen,rows,source_sha=frozen["source_sha"],runner=stored)
    # Environment is measured independently on each invocation and is
    # deliberately not required to match another host.
    require(type(report.get("environment")) is dict and
            set(report["environment"])=={"python","platform"} and
            all(_text(v) for v in report["environment"].values()),"missing environment")
    rebuilt["environment"]=report["environment"]
    rebuilt.pop("id")
    require(_json(_seal(rebuilt))==_json(report),"report event/aggregate mismatch")
    return report


def compare_reproduction(frozen,rows,original,reproduced,*,reviewer,disclosure):
    """Compare complete lab reports; never certify reviewer independence.

    Time and host differences are reported, not used as proof disagreements.
    Both input reports are historical data, not trusted fresh replay.
    """
    require(_text(reviewer) and _text(disclosure),"reviewer and disclosure required")
    require(_json(frozen)==_json(freeze(frozen["plan"],rows,frozen["source_sha"])),
            "frozen input mismatch")
    a=_validate_lab_report(frozen,rows,original)
    b=_validate_lab_report(frozen,rows,reproduced)
    discrepancies=[]
    for x,y in zip(a["events"],b["events"]):
        left={k:x["result"][k] for k in ("status","observation")}
        right={k:y["result"][k] for k in ("status","observation")}
        if _json(left)!=_json(right):
            discrepancies.append({"case":x["case"],"arm":x["arm"],"original":left,
                                  "reproduced":right})
    return _seal({"version":"mathos-reproduction-comparison/v1","frozen_plan":frozen["id"],
                  "source_sha":frozen["source_sha"],"original":a["id"],"reproduced":b["id"],
                  "reviewer":reviewer,"disclosure":disclosure,
                  "independence_authenticated":False,"fresh_execution_authenticated":False,
                  "total_comparisons":len(a["events"]),"discrepancies":discrepancies,
                  "same_report":a["id"]==b["id"],
                  "environments":{"original":a["environment"],"reproduced":b["environment"]},
                  "elapsed_wall_ns":{arm:{"original":a["summary"][arm]["elapsed_wall_ns"],
                                         "reproduced":b["summary"][arm]["elapsed_wall_ns"]}
                                     for arm in ARMS}})


def main(argv=None):
    import argparse
    from pathlib import Path
    from remetheon.memory.theorem_memory import TheoremMemory

    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("commit","challenges","evaluate"):
        command=sub.add_parser(name)
        command.add_argument("--corpus",type=Path,required=True)
        command.add_argument("--salt-file",type=Path,required=True)
        if name=="commit":
            command.add_argument("--source-sha",required=True)
            command.add_argument("--registration",required=True)
            command.add_argument("--work-cap",type=int,required=True)
            command.add_argument("--check-cap",type=int,required=True)
        else:
            command.add_argument("--commitment",type=Path,required=True)
        if name=="evaluate":
            command.add_argument("--submission",type=Path,required=True)
            command.add_argument("--mathlib-root")
            command.add_argument("--lean")
            command.add_argument("--checker-timeout",type=int,required=True)
    compare=sub.add_parser("compare")
    for arg in ("frozen","corpus","original","reproduced"):
        compare.add_argument("--"+arg,type=Path,required=True)
    compare.add_argument("--reviewer",required=True)
    compare.add_argument("--disclosure",required=True)
    args=p.parse_args(argv)
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    if args.command=="compare":
        result=compare_reproduction(load(args.frozen),load(args.corpus),load(args.original),
                                    load(args.reproduced),reviewer=args.reviewer,
                                    disclosure=args.disclosure)
    else:
        corpus=load(args.corpus)
        salt=args.salt_file.read_text(encoding="utf-8").strip()
        if args.command=="commit":
            result=commit_corpus(corpus,salt=salt,source_sha=args.source_sha,
                                 registration=args.registration,work_cap=args.work_cap,
                                 check_cap=args.check_cap)
        elif args.command=="challenges":
            result=challenges(load(args.commitment),corpus,salt=salt)
        else:
            require(args.checker_timeout>0,"positive checker timeout required")
            memory=TheoremMemory(":memory:",lean=args.lean,mathlib_root=args.mathlib_root,
                                 timeout=args.checker_timeout)
            try:
                result=evaluate_packets(memory,load(args.commitment),corpus,
                                        load(args.submission),salt=salt)
            finally:
                memory.close()
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
