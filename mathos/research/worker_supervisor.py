"""One operator-approved local worker execution with bounded process supervision.

Linux trusted host only. No HTTP, remote transport, provider calls or central
proof admission. Per-process rlimits and a process-group deadline are defense
in depth, not cgroup isolation or a hostile-code sandbox.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

VERSION="mathos-worker-execution/v1"
POLICY={"wall_seconds":120,"cpu_seconds_per_process":60,
        "address_space_bytes_per_process":4*1024**3,
        "file_bytes_per_process":16*1024**2,"open_files_per_process":128,
        "backend_timeout_seconds":20,"max_envelope_bytes":1024**2,
        "max_actions":16}
WORKER_ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
STATUSES={"response_written","unresolved","deadline_exceeded","interrupted",
          "worker_failed","invalid_response","unavailable","output_conflict"}


def _linux():
    return (sys.platform.startswith("linux") and hasattr(os,"killpg")
            and hasattr(os,"waitid") and hasattr(os,"WNOWAIT"))


def _read(path):
    with Path(path).open("rb") as f:
        raw=f.read(POLICY["max_envelope_bytes"]+1)
    if len(raw)>POLICY["max_envelope_bytes"]:
        raise ValueError("envelope exceeds byte limit")
    return raw


def _write(path,raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def _key():
    key=bytes.fromhex(os.environ.get("MATHOS_WORKER_KEY",""))
    if len(key)!=32:
        raise ValueError("exactly 32 random bytes required")
    return key


def _apply_limits():
    import resource
    for which,wanted in (
        (resource.RLIMIT_CPU,POLICY["cpu_seconds_per_process"]),
        (resource.RLIMIT_AS,POLICY["address_space_bytes_per_process"]),
        (resource.RLIMIT_FSIZE,POLICY["file_bytes_per_process"]),
        (resource.RLIMIT_NOFILE,POLICY["open_files_per_process"]),
        (resource.RLIMIT_CORE,0)):
        soft,hard=resource.getrlimit(which)
        # Never relax a previously imposed soft or hard limit.
        ceiling=min([wanted]+[v for v in (soft,hard) if v!=resource.RLIM_INFINITY])
        resource.setrlimit(which,(ceiling,ceiling))
    os.umask(0o077)


def _supervise(cmd,env,*,seconds):
    """Private process primitive; public CLI exposes no arbitrary command."""
    proc=None
    try:
        proc=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            start_new_session=True)
        try:
            # Leave the leader unreaped until group cleanup. This also avoids
            # reusing the leader PID before the group kill.
            deadline=time.monotonic()+seconds
            while True:
                result=os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
                if result is not None:
                    return "exited" if result.si_code==os.CLD_EXITED and result.si_status==0 else "worker_failed"
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    return "deadline_exceeded"
                time.sleep(min(0.05,remaining))
        except KeyboardInterrupt:
            return "interrupted"
        finally:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
    except OSError:
        return "unavailable"


def _worker_env(key):
    # The trusted backend may need a preinstalled elan/lake environment.
    # No provider or unrelated service tokens are intentionally forwarded.
    allowed=("PATH","HOME","LANG","LC_ALL","LC_CTYPE","ELAN_HOME",
             "XDG_CACHE_HOME","XDG_DATA_HOME","TZ")
    env={k:os.environ[k] for k in allowed if k in os.environ}
    env["MATHOS_WORKER_KEY"]=key.hex()
    return env


def _request(mode, envelope,worker,key):
    from mathos.research import authenticated_exchange as legacy
    if mode=="legacy":
        body=legacy._open(key,"mathos-worker-request/v1",envelope)
        legacy._check_request(body,worker,int(time.time()))
        return body, None
    from mathos.research import managed_workers
    body,inner,_=managed_workers._request(envelope,worker,key,int(time.time()))
    return inner,body["actions"]


def _check_response(mode,request,response,worker,key):
    """Authenticate response binding, not mathematical correctness."""
    from mathos.research import authenticated_exchange as legacy
    from remetheon.memory.theorem_memory import _digest
    if mode=="managed":
        from mathos.research import managed_workers as managed
        body,inner,derived=managed._request(request,worker,key,int(time.time()))
        reply=legacy._open(key,managed.RESPONSE_DOMAIN,response)
        if set(reply)!={"request_digest","exchange"} or reply["request_digest"]!=_digest(body):
            raise ValueError("managed response mismatch")
        managed._packet(reply["exchange"])
        response=reply["exchange"]
        key=derived
    else:
        inner,_=_request(mode,request,worker,key)
    reply=legacy._open(key,"mathos-worker-response/v1",response)
    if (set(reply)!={"request_digest","worker","nonce","packet"}
            or reply["request_digest"]!=_digest(inner)
            or reply["worker"]!=worker or reply["nonce"]!=inner["nonce"]
            or type(reply["packet"]) is not dict):
        raise ValueError("response binding mismatch")


def _child(args):
    _apply_limits()
    key=_key()
    # Never leave the signing key in the environment inherited by Lean.
    os.environ.pop("MATHOS_WORKER_KEY",None)
    request=json.loads(_read(args.request))
    _,signed_actions=_request(args.mode,request,args.worker,key)
    from remetheon.memory.theorem_memory import TheoremMemory
    memory=TheoremMemory(args.db,lean=args.lean,mathlib_root=args.mathlib_root,
                         timeout=POLICY["backend_timeout_seconds"])
    try:
        if args.mode=="managed":
            from mathos.research import managed_workers
            response=managed_workers.respond(memory,request,args.worker,key)
        else:
            from mathos.research import authenticated_exchange
            response=authenticated_exchange.respond(memory,request,args.worker,key,
                                                     actions=args.actions)
        if response is not None:
            raw=json.dumps(response,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
            if len(raw)>POLICY["max_envelope_bytes"]:
                raise ValueError("response too large")
            _write(args.output,raw)
        _write(args.marker,b"response" if response is not None else b"unresolved")
    finally:
        memory.close()


def run(args):
    start=time.monotonic()
    request_digest=None
    actions=None
    def receipt(status):
        return {"version":VERSION,"status":status,"mode":args.mode,
                "elapsed_ms":max(0,int((time.monotonic()-start)*1000)),
                "request_file_sha256":request_digest,"actions":actions,
                "policy":dict(POLICY),"central_proof_admitted":False,
                "independent_review":False,
                "scope":"local worker execution outcome only"}
    if not _linux():
        return receipt("unavailable")
    if not args.approve_local_execution:
        raise ValueError("explicit local execution approval required")
    if not WORKER_ID.fullmatch(args.worker):
        raise ValueError("invalid worker identity")
    if args.mode=="legacy":
        if type(args.actions) is not int or not 1<=args.actions<=POLICY["max_actions"]:
            raise ValueError("explicit legacy action budget required")
        actions=args.actions
    elif args.actions is not None:
        raise ValueError("managed action budget cannot be overridden")
    key=_key()
    db=Path(args.db).resolve(strict=True)
    if not db.is_file():
        raise ValueError("existing private worker database required")
    if os.path.lexists(args.output):
        return receipt("output_conflict")
    raw=_read(args.request)
    request_digest=hashlib.sha256(raw).hexdigest()
    request=json.loads(raw)
    try:
        _,signed_actions=_request(args.mode,request,args.worker,key)
    except ImportError:
        return receipt("unavailable")
    if args.mode=="managed":
        if type(signed_actions) is not int or not 1<=signed_actions<=POLICY["max_actions"]:
            raise ValueError("signed action budget outside policy")
        actions=signed_actions
    # Child reads an immutable private copy of the authenticated request.
    with tempfile.TemporaryDirectory(prefix="mathos-worker-") as directory:
        fixed=Path(directory)/"request.json"
        output=Path(directory)/"response.json"
        marker=Path(directory)/"outcome"
        _write(fixed,raw)
        cmd=[sys.executable,"-m","mathos.research.worker_supervisor","_child",
             "--db",str(db),"--worker",args.worker,"--mode",args.mode,
             "--request",str(fixed),"--output",str(output),"--marker",str(marker)]
        if args.mode=="legacy":
            cmd+=["--actions",str(actions)]
        if args.lean:
            cmd+=["--lean",os.path.abspath(args.lean)]
        if args.mathlib_root:
            cmd+=["--mathlib-root",str(Path(args.mathlib_root).resolve(strict=True))]
        result=_supervise(cmd,_worker_env(key),seconds=POLICY["wall_seconds"])
        if result!="exited":
            return receipt(result)
        try:
            with marker.open("rb") as f:
                outcome=f.read(16)
            if outcome==b"unresolved" and not output.exists():
                return receipt("unresolved")
            if outcome!=b"response":
                return receipt("invalid_response")
            raw=_read(output)
            _check_response(args.mode,request,json.loads(raw),args.worker,key)
        except (OSError,ValueError,TypeError,KeyError,RecursionError):
            return receipt("invalid_response")
        try:
            _write(args.output,raw)
        except FileExistsError:
            return receipt("output_conflict")
        return receipt("response_written")


def _interrupt(*_):
    raise KeyboardInterrupt


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("run","_child"))
    parser.add_argument("--db",required=True)
    parser.add_argument("--worker",required=True)
    parser.add_argument("--mode",choices=("legacy","managed"),required=True)
    parser.add_argument("--request",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--actions",type=int)
    parser.add_argument("--lean")
    parser.add_argument("--mathlib-root")
    parser.add_argument("--marker",help=argparse.SUPPRESS)
    parser.add_argument("--approve-local-execution",action="store_true")
    args=parser.parse_args(argv)
    try:
        if args.command=="_child":
            if not _linux() or not args.marker:
                parser.error("unsupported internal worker")
            _child(args)
        else:
            if args.marker:
                parser.error("marker is internal")
            # CLI shutdown requests interrupt the supervised wait; the child
            # process group is killed in its cleanup path. Hard crashes remain
            # an external service-manager responsibility.
            previous=signal.signal(signal.SIGTERM,_interrupt)
            try:
                result=run(args)
            except KeyboardInterrupt:
                return 130
            finally:
                signal.signal(signal.SIGTERM,previous)
            print(json.dumps(result,sort_keys=True,allow_nan=False))
            return 0 if result["status"] in ("response_written","unresolved") else 1
    except (OSError,ValueError,TypeError,KeyError,ImportError,RecursionError):
        parser.error("worker execution unavailable or request invalid; check local configuration")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
