"""Command-line local research coordinator and independent worker processes."""
import argparse
import json
from pathlib import Path
import time

from remetheon.memory.parallel_research import ResearchQueue, execute_task
from remetheon.memory.theorem_memory import TheoremMemory, INIT_PROFILE, MATHLIB_PROFILE


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue", required=True)
    sub = p.add_subparsers(dest="command", required=True)
    submit = sub.add_parser("submit")
    submit.add_argument("goal", help="UMIR JSON file")
    submit.add_argument("--profile", choices=(INIT_PROFILE, MATHLIB_PROFILE), default=INIT_PROFILE)
    submit.add_argument("--method", default="adaptive")
    submit.add_argument("--work-budget", type=int)
    worker = sub.add_parser("worker")
    worker.add_argument("--name", required=True)
    worker.add_argument("--lease", type=float, default=300)
    verify = sub.add_parser("verify")
    status = sub.add_parser("status")
    status.add_argument("id")
    status.add_argument("--memory", help="central database for fresh proof replay")
    status.add_argument("--mathlib-root")
    status.add_argument("--timeout", type=float)
    retry = sub.add_parser("retry")
    retry.add_argument("id")
    for cmd in (worker, verify):
        cmd.add_argument("--memory", required=True)
        cmd.add_argument("--mathlib-root")
        cmd.add_argument("--timeout", type=float)
        cmd.add_argument("--watch", action="store_true",
                         help="continue polling until interrupted")
    a = p.parse_args(argv)
    if getattr(a, "memory", None) and Path(a.memory).resolve() == Path(a.queue).resolve():
        p.error("queue and theorem databases must be distinct")
    q = ResearchQueue(a.queue)
    mem = None
    try:
        if a.command == "submit":
            print(q.submit(json.loads(Path(a.goal).read_text()),profile=a.profile,
                           method=a.method,work_budget=a.work_budget),flush=True)
        elif a.command == "retry":
            q.retry(a.id)
        else:
            if a.memory:
                mem = TheoremMemory(a.memory,mathlib_root=a.mathlib_root,timeout=a.timeout)
            if a.command == "status":
                print(json.dumps(q.status(a.id,memory=mem)),flush=True)
                return
            while True:
                if a.command == "verify":
                    event = q.accept_next(mem)
                else:
                    profiles = [INIT_PROFILE]
                    if a.mathlib_root:
                        profiles.append(MATHLIB_PROFILE)
                    task = q.claim(a.name,lease=a.lease,profiles=profiles)
                    if task is None:
                        event = None
                    else:
                        try:
                            event = {"id":task["id"],"status":execute_task(q,task,mem)}
                        except ValueError as exc:
                            # An expired lease must not publish a result.
                            event = {"id":task["id"],"status":"worker_error","detail":str(exc)}
                if event is not None:
                    print(json.dumps(event),flush=True)
                elif not a.watch:
                    return
                else:
                    time.sleep(1)
    finally:
        if mem is not None:
            mem.close()
        q.close()


if __name__ == "__main__":
    main()
