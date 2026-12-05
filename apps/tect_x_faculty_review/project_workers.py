"""Local project-scoped adapter for existing managed worker leases."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, closing
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import stat

if __package__:
    from . import project_access as projects
else:
    import project_access as projects

from remetheon.memory.theorem_memory import TheoremMemory, ReplayFailure, _digest, _id
from mathos.research.research_acceleration import GapAgenda
from mathos.research import managed_workers as managed
from mathos.research import managed_worker_cli as files

VERSION="project-worker/v1"
MAX_ACTIONS=8
MAX_LIFETIME=300
MAX_ACTIVE=4


def identity(project,label):
    managed._worker(label)
    return "p-"+_digest([VERSION,project.id,project.binding,label])[:62]


def credential(project,label,seed):
    worker=identity(project,label)
    key=hmac.new(managed._secret(seed),
        ("mathos-project-worker-key/v1\n"+project.id+"\n"+project.binding+"\n"+worker).encode(),
        hashlib.sha256).digest()
    return worker,key


@contextmanager
def registry(review,config,project_id,*,lean=None,mathlib_root=None):
    catalog=projects.read_catalog(config,review)
    project=catalog.get(project_id)
    if project is None:
        raise ValueError("unknown project")
    path=project.checked_path()
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=0.25)) as db:
        db.execute("SELECT seq,id,body,proof,attempts FROM acceleration_gap LIMIT 0")
    memory=TheoremMemory(path,lean=lean,mathlib_root=mathlib_root,timeout=20)
    try:
        yield project,managed.ManagedWorkers(GapAgenda(memory))
    finally:
        memory.close()


def _check_registry(reg,project):
    path=project.checked_path()
    row=next((r for r in reg.db.execute("PRAGMA database_list") if r[1]=="main"),None)
    if row is None or not row[2] or Path(row[2]).resolve(strict=True)!=path:
        raise ValueError("registry does not match project store")


def _private_output(path):
    parent=Path(path).absolute().parent
    info=parent.stat()
    if (parent.resolve(strict=True)!=parent or not stat.S_ISDIR(info.st_mode)
            or info.st_uid!=os.geteuid() or info.st_mode & 0o077):
        raise ValueError("private owner-controlled output directory required")


def issue(reg,project,label,seed,job,*,actions,lifetime=MAX_LIFETIME,now=None):
    _id(job)
    now=managed._clock(now)
    if type(actions) is not int or not 1<=actions<=MAX_ACTIONS:
        raise ValueError("project action ceiling")
    if type(lifetime) is not int or not 1<=lifetime<=MAX_LIFETIME:
        raise ValueError("project lease lifetime ceiling")
    _check_registry(reg,project)
    worker,key=credential(project,label,seed)
    # Serialized only under the existing single central writer contract.
    if reg.db.execute("""SELECT count(*) FROM managed_worker_lease
            WHERE state='issued' AND expires>?""",(now,)).fetchone()[0]>=MAX_ACTIVE:
        raise ValueError("project active lease ceiling")
    if reg.db.execute("""SELECT 1 FROM managed_worker_lease
            WHERE job=? AND state='issued' AND expires>?""",(job,now)).fetchone():
        raise ValueError("job already leased")
    return reg.issue(job,worker,key,actions=actions,lifetime=lifetime,now=now)


def accept(reg,project,label,seed,request,response,*,now=None):
    _check_registry(reg,project)
    worker,key=credential(project,label,seed)
    now=managed._clock(now)
    body,inner,_=managed._request(request,worker,key,now)
    if body["actions"]>MAX_ACTIONS or inner["expires"]-inner["issued"]>MAX_LIFETIME:
        raise ValueError("project lease outside policy")
    status=reg.accept(request,response,worker,key,now=now)
    return {"version":VERSION,"project_id":project.id,"job_id":inner["request"]["job"],
            "request_digest":_digest(body),"status":status,
            "independent_review":False,"scope":"exact managed gap task only"}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("register","rotate","revoke","credential","issue","accept"))
    p.add_argument("--review-db",type=Path,required=True)
    p.add_argument("--project-config",type=Path,required=True)
    p.add_argument("--project",required=True)
    p.add_argument("--worker",required=True,help="operator's project-local worker label")
    p.add_argument("--job")
    p.add_argument("--actions",type=int)
    p.add_argument("--lifetime",type=int,default=MAX_LIFETIME)
    p.add_argument("--request")
    p.add_argument("--response")
    p.add_argument("--output")
    p.add_argument("--lean")
    p.add_argument("--mathlib-root")
    p.add_argument("--approve-local-operation",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_local_operation or os.name!="posix":
        p.error("explicit local POSIX operator approval required")
    if a.lean and not Path(a.lean).is_absolute():
        p.error("trusted Lean executable must be absolute")
    if a.command in ("credential","issue") and (not a.output or os.path.lexists(a.output)):
        p.error("new private output file required")
    if a.command=="issue" and (not a.job or a.actions is None):
        p.error("exact job and action budget required")
    if a.command=="accept" and (not a.request or not a.response):
        p.error("request and response required")
    previous_umask=os.umask(0o077)
    try:
        if a.command in ('credential','issue'):
            _private_output(a.output)
        seed=None
        if a.command!="revoke":
            seed=managed._secret(bytes.fromhex(os.environ.pop("MATHOS_PROJECT_WORKER_SEED","")))
        with registry(a.review_db,a.project_config,a.project,lean=a.lean,mathlib_root=a.mathlib_root) as (project,reg):
            worker=identity(project,a.worker)
            key=None if seed is None else credential(project,a.worker,seed)[1]
            if a.command=="register":
                result={"status":"registered","epoch":reg.register(worker,key)}
            elif a.command=="rotate":
                result={"status":"rotated","epoch":reg.rotate(worker,key)}
            elif a.command=="revoke":
                reg.revoke(worker)
                result={"status":"revoked"}
            elif a.command=="credential":
                epoch=reg._active(worker,key)
                files.write(a.output,{"version":VERSION,"project_id":project.id,
                                      "worker":worker,"key":key.hex(),"epoch":epoch})
                result={"status":"private_credential_written"}
            elif a.command=="issue":
                request=issue(reg,project,a.worker,seed,a.job,actions=a.actions,lifetime=a.lifetime)
                files.write(a.output,request)
                result={"status":"request_written"}
            else:
                result=accept(reg,project,a.worker,seed,files.read(a.request),files.read(a.response))
        print(json.dumps(result,sort_keys=True,allow_nan=False))
        return 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError,sqlite3.Error,ReplayFailure):
        print(json.dumps({"version":VERSION,"status":"operation_unavailable_or_rejected",
                          "independent_review":False},sort_keys=True))
        return 1
    finally:
        os.umask(previous_umask)


if __name__=="__main__":
    raise SystemExit(main())
