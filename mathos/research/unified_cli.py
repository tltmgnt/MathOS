"""Local process CLI for the unified research frontier."""
import argparse
import json
import time
from pathlib import Path

from mathos.research.unified_research import UnifiedResearch
from mathos.research.domain_router import catalog
from remetheon.memory.theorem_memory import TheoremMemory,INIT_PROFILE,MATHLIB_PROFILE


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",required=True)
    s=p.add_subparsers(dest="command",required=True)
    s.add_parser("catalog")
    submit=s.add_parser("submit")
    submit.add_argument("request")
    status=s.add_parser("status")
    status.add_argument("kind",choices=["domain","theorem"])
    status.add_argument("id")
    status.add_argument("--memory")
    status.add_argument("--mathlib-root")
    expand=s.add_parser("expand")
    expand.add_argument("evidence")
    retry=s.add_parser("retry")
    retry.add_argument("kind",choices=["domain","theorem"])
    retry.add_argument("id")
    for command in ("worker","verify"):
        a=s.add_parser(command)
        a.add_argument("kind",choices=["domain","theorem"])
        a.add_argument("--name",default="worker")
        a.add_argument("--lease",type=float,default=300)
        a.add_argument("--watch",action="store_true")
        a.add_argument("--memory")
        a.add_argument("--mathlib-root")
        a.add_argument("--timeout",type=float)
        a.add_argument("--expand",action="store_true")
    a=p.parse_args(argv)
    q=UnifiedResearch(a.queue)
    m=None
    def show(value):
        print(json.dumps(value,sort_keys=True),flush=True)
    try:
        if a.command=="catalog":
            show(catalog())
        elif a.command=="submit":
            show(q.enqueue(json.loads(Path(a.request).read_text(encoding="utf-8"))))
        elif a.command=="expand":
            show(q.expand(a.evidence))
        elif a.command=="retry":
            (q.retry_domain if a.kind=="domain" else q.retry)(a.id)
        else:
            if a.kind=="theorem":
                if a.command!="status" and not a.memory:
                    p.error("theorem workers/verifier require a separate memory database")
                if a.memory:
                    if Path(a.memory).resolve()==Path(a.queue).resolve():
                        p.error("queue and memory must be separate")
                    m=TheoremMemory(a.memory,mathlib_root=a.mathlib_root,
                                    timeout=getattr(a,"timeout",None))
            if a.command=="status":
                show(q.domain_status(a.id) if a.kind=="domain" else q.status(a.id,memory=m))
                return
            while True:
                if a.kind=="domain":
                    event=q.work_domain(a.name,lease=a.lease) if a.command=="worker" else q.accept_domain()
                    if event and a.command=="verify" and a.expand and event.get("evidence"):
                        event["children"]=q.expand(event["evidence"])
                else:
                    profiles=[INIT_PROFILE]+([MATHLIB_PROFILE] if a.mathlib_root else [])
                    event=q.work_theorem(a.name,m,lease=a.lease,profiles=profiles) if a.command=="worker" else q.accept_next(m)
                if event is not None:
                    show(event)
                elif not a.watch:
                    return
                else:
                    time.sleep(1)
    finally:
        if m is not None:
            m.close()
        q.close()


if __name__=="__main__":
    main()
