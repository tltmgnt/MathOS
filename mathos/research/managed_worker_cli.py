"""Operator-run managed worker file exchange. No network or provider calls."""
import argparse
import json
import os
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure
from mathos.research.research_acceleration import GapAgenda
from mathos.research import managed_workers as workers


def read(path):
    with Path(path).open("rb") as f:
        raw=f.read(workers.MAX_PACKET_BYTES+1)
    if len(raw)>workers.MAX_PACKET_BYTES:
        raise ValueError("file exceeds byte budget")
    return json.loads(raw)


def write(path,value):
    raw=(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if len(raw)>workers.MAX_PACKET_BYTES:
        raise ValueError("output exceeds byte budget")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    p.add_argument("--lean")
    p.add_argument("--mathlib-root")
    p.add_argument("--approve-local-operation",action="store_true")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("register","rotate","revoke","issue","respond","accept"):
        c=sub.add_parser(name)
        c.add_argument("--worker",required=True)
        if name=="issue":
            c.add_argument("--job",required=True)
            c.add_argument("--actions",required=True,type=int)
            c.add_argument("--lifetime",type=int,default=300)
            c.add_argument("--output",required=True)
        elif name=="respond":
            c.add_argument("--request",required=True)
            c.add_argument("--output",required=True)
        elif name=="accept":
            c.add_argument("--request",required=True)
            c.add_argument("--response",required=True)
    a=p.parse_args(argv)
    if not a.approve_local_operation:
        p.error("explicit local operator approval required")
    if os.name!="posix":
        p.error("managed exchange requires private POSIX files")
    memory=None
    try:
        key=None if a.command=="revoke" else workers._secret(bytes.fromhex(
            os.environ.get("MATHOS_WORKER_KEY","")))
        workers._worker(a.worker)
        # Refuse a typo or newly created store; worker/central DBs are operator provisioned.
        db=Path(a.db).resolve(strict=True)
        if not db.is_file():
            raise ValueError("existing database required")
        if a.command in ("issue","respond") and os.path.lexists(a.output):
            raise FileExistsError("output already exists")
        memory=TheoremMemory(db,lean=a.lean,mathlib_root=a.mathlib_root,timeout=20)
        if a.command=="respond":
            result=workers.respond(memory,read(a.request),a.worker,key)
            if result is None:
                status={"status":"unresolved"}
            else:
                write(a.output,result)
                status={"status":"response_written"}
        else:
            registry=workers.ManagedWorkers(GapAgenda(memory))
            if a.command=="register":
                status={"status":"registered","epoch":registry.register(a.worker,key)}
            elif a.command=="rotate":
                status={"status":"rotated","epoch":registry.rotate(a.worker,key)}
            elif a.command=="revoke":
                registry.revoke(a.worker)
                status={"status":"revoked"}
            elif a.command=="issue":
                result=registry.issue(a.job,a.worker,key,actions=a.actions,lifetime=a.lifetime)
                write(a.output,result)
                status={"status":"request_written"}
            else:
                status={"status":registry.accept(read(a.request),read(a.response),a.worker,key)}
        print(json.dumps(status,sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError,RecursionError,ReplayFailure):
        p.error("managed exchange failed; check approved local configuration and lease state")
    finally:
        if memory is not None:
            memory.close()


if __name__=="__main__":
    main()
