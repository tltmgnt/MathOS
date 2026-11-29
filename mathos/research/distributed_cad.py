"""Portable, data-only CAD work packages and coordinator-side admission.

No shared filesystem or database is needed by workers. Digests bind
content, not worker identity. The coordinator replays every result
against its own dependencies before lease-fenced publication.
"""
import hashlib
import json
import time
from math import isfinite
from mathos.research import persistent_real_cad as d
from mathos.research import recursive_real_cad as cad
from mathos.research import real_algebraic_qe as a
from mathos.research import bivariate_cad as b
from mathos.research import navier_stokes_polynomial_lyapunov as p
from mathos.research.analytic_intervals import pack


def digest(value):
    return hashlib.sha256(d._json(value).encode("utf-8")).hexdigest()


def _dependencies(task,n):
    if type(task) is not dict or set(task)!={"key","kind","payload","token"}:
        raise ValueError("invalid task")
    if type(task["token"]) is not str or not task["token"]:
        raise ValueError("invalid lease token")
    x=task["payload"]
    if task["kind"]=="projection":
        if type(x) is not int or not 1<=x<n or task["key"]!="p:"+str(x):
            raise ValueError("invalid projection task")
        return ["p:"+str(x+1)]
    if (task["kind"]!="stack" or type(x) is not list or len(x)>=n or
            any(type(i) is not int or i<0 for i in x) or task["key"]!=d._stack_key(x)):
        raise ValueError("invalid stack task")
    return ["p:"+str(i) for i in range(1,len(x)+2)]+[
        d._stack_key(x[:i]) for i in range(len(x))]


def _config(config):
    if type(config) is not dict or set(config)!={"version","polynomials","formula","quantifiers","bits","free"} or config["version"]!="persistent-real-cad/v1":
        raise ValueError("invalid configuration")
    q=config["quantifiers"]
    k=config["free"]
    if (type(q) is not list or not q or any(x not in ("exists","forall") for x in q)
            or type(k) is not int or not 0<=k<len(q) or q[:k]!=["exists"]*k):
        raise ValueError("invalid quantifier prefix")
    a._bits(config["bits"])
    fs=[p.read(p.rows(f),len(q)) for f in d._level(config["polynomials"])]
    if d._packed(fs)!=config["polynomials"]:
        raise ValueError("noncanonical input polynomials")
    a._formula(config["formula"],len(fs))
    return len(q)


def _body(package):
    if type(package) is not dict or set(package)!={"id","body"} or digest(package["body"])!=package["id"]:
        raise ValueError("work package identity mismatch")
    body=package["body"]
    if type(body) is not dict or set(body)!={"version","config","task","dependencies"} or body["version"]!="portable-cad-task/v1":
        raise ValueError("invalid work package")
    keys=_dependencies(body["task"],_config(body["config"]))
    records=body["dependencies"]
    if (type(records) is not list or any(type(r) is not dict or set(r)!={"key","result"} for r in records)
            or [r["key"] for r in records]!=keys):
        raise ValueError("dependency order or identity mismatch")
    return body


class _Worker:
    """Reuse pure computation methods; no coordinator database access."""
    _fiber=d.PersistentCAD._fiber
    _prefix=d.PersistentCAD._prefix
    _compute=d.PersistentCAD._compute

    def __init__(self,body):
        self._config=body["config"]
        self.results={r["key"]:r["result"] for r in body["dependencies"]}

    def _done(self,key):
        return self.results[key]


def _package(job,task):
    keys=_dependencies(task,len(job._config["quantifiers"]))
    body={"version":"portable-cad-task/v1","config":job._config,"task":task,
          "dependencies":[{"key":key,"result":job._done(key)} for key in keys]}
    body=json.loads(d._json(body))
    return {"id":digest(body),"body":body}


def claim(job,lease_seconds=3600):
    if type(lease_seconds) not in (float,int) or not isfinite(lease_seconds) or lease_seconds<=0:
        raise ValueError("positive finite lease required")
    task=job._claim(time.time(),lease_seconds)
    if task is None:
        return None
    try:
        return _package(job,task)
    except BaseException as e:
        job._release(task,e)
        raise


def compute(package):
    body=_body(package)
    result=_Worker(body)._compute(body["task"])
    evidence={"version":"portable-cad-result/v1","task_id":package["id"],"result":result}
    return {"id":digest(evidence),"body":evidence}


def _check_result(package,evidence):
    body=_body(package)
    if type(evidence) is not dict or set(evidence)!={"id","body"} or digest(evidence["body"])!=evidence["id"]:
        raise ValueError("result identity mismatch")
    e=evidence["body"]
    if (type(e) is not dict or set(e)!={"version","task_id","result"} or
            e["version"]!="portable-cad-result/v1" or e["task_id"]!=package["id"]):
        raise ValueError("result does not bind this task")
    worker=_Worker(body)
    task=body["task"]
    r=e["result"]
    if task["kind"]=="projection":
        expected=worker._compute(task)
    else:
        path=task["payload"]
        prefix=worker._prefix(path)
        fiber,u,B=worker._fiber(len(path),prefix)
        intervals=b._fiber_intervals(u,body["config"]["bits"],B,
                                      b._decode_intervals(r["intervals"]))
        expected={"path":path,"fiber_degrees":[max(f,default=-1) for f in fiber],
                  "intervals":[[pack(l),pack(h)] for l,h in intervals],
                  "cells":a._cells(fiber,u,intervals)}
    if d._json(expected)!=d._json(r):
        raise ValueError("mathematical result replay mismatch")
    return r


def _current(job,package):
    body=_body(package)
    task=body["task"]
    row=job.db.execute("SELECT kind,payload,state,token,deadline FROM cad_tasks WHERE key=?",
                       (task["key"],)).fetchone()
    if (row is None or row[2]!="leased" or row[3]!=task["token"] or row[4]<=time.time()):
        return False
    if row[0]!=task["kind"] or json.loads(row[1])!=task["payload"]:
        raise ValueError("task metadata mismatch")
    if d._json(_package(job,task))!=d._json(package):
        raise ValueError("package differs from coordinator dependencies")
    return True


def renew(job,package,lease_seconds=3600):
    """Only the coordinator clock decides expiry. Expired claims cannot renew."""
    if type(lease_seconds) not in (float,int) or not isfinite(lease_seconds) or lease_seconds<=0:
        raise ValueError("positive finite lease required")
    if not _current(job,package):
        return False
    task=package["body"]["task"]
    with job._transaction():
        now=time.time()
        cur=job.db.execute("""UPDATE cad_tasks SET deadline=max(deadline,?)
            WHERE key=? AND state='leased' AND token=? AND deadline>?""",
            (now+lease_seconds,task["key"],task["token"],now))
        return cur.rowcount==1


def submit(job,package,evidence):
    """Validate against authoritative dependencies, then publish atomically.

    Invalid evidence does not consume the lease or overwrite good work.
    A lease can expire during replay; publication is checked again.
    """
    if not _current(job,package):
        return {"status":"lease_lost"}
    r=_check_result(package,evidence)
    ok=job._publish(package["body"]["task"],r,time.time())
    return {"status":"checkpoint_committed" if ok else "lease_lost"}


def verify_result(package,evidence):
    """Relative replay only; a coordinator must still authenticate dependencies."""
    try:
        _check_result(package,evidence)
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError):
        return False


def _isolation_context(package):
    body=_body(package)
    task=body["task"]
    if task["kind"]!="stack":
        raise ValueError("fiber task required")
    worker=_Worker(body)
    path=task["payload"]
    fiber,u,B=worker._fiber(len(path),worker._prefix(path))
    return body,task,fiber,u,B,a._sturm(u)


def _checkpoint(package,pending,finished):
    body={"version":"portable-cad-isolation/v1","task_id":package["id"],
          "pending":[[pack(l),pack(r)] for l,r in sorted(pending)],
          "finished":[[pack(l),pack(r)] for l,r in sorted(finished)]}
    return {"id":digest(body),"body":body}


def isolation_start(package):
    """Create a portable root-isolation frontier for a leased fiber."""
    _,_,_,_,B,chain=_isolation_context(package)
    pending=[(-B,B)] if a._count(chain,-B,B) else []
    return _checkpoint(package,pending,[])


def isolation_step(package,checkpoint):
    """Replay a complete partial root cover and perform one interval operation.

    No missing positive-count interval can be hidden by a checkpoint.
    Caller may persist the returned JSON between calls on any worker.
    """
    from fractions import Fraction as Q
    body,task,fiber,u,B,chain=_isolation_context(package)
    if (type(checkpoint) is not dict or set(checkpoint)!={"id","body"} or
            digest(checkpoint["body"])!=checkpoint["id"]):
        raise ValueError("isolation checkpoint identity mismatch")
    c=checkpoint["body"]
    if (type(c) is not dict or set(c)!={"version","task_id","pending","finished"} or
            c["version"]!="portable-cad-isolation/v1" or c["task_id"]!=package["id"]):
        raise ValueError("isolation checkpoint task mismatch")
    pending=b._decode_intervals(c["pending"])
    finished=b._decode_intervals(c["finished"])
    if checkpoint!=_checkpoint(package,pending,finished):
        raise ValueError("noncanonical isolation checkpoint")
    eps=Q(1,1<<body["config"]["bits"])
    previous=-B
    total=0
    for (l,r),done in sorted([(x,False) for x in pending]+[(x,True) for x in finished]):
        if not previous<=l<r<=B:
            raise ValueError("overlapping or out-of-range intervals")
        count=a._count(chain,l,r)
        if count<1 or (done and (count!=1 or r-l>eps)):
            raise ValueError("invalid partial isolation interval")
        total+=count
        previous=r
    if total!=a._count(chain,-B,B):
        raise ValueError("partial cover lost roots")
    if pending:
        l,r=pending.pop(0)
        count=a._count(chain,l,r)
        if count==1 and r-l<=eps:
            finished.append((l,r))
        else:
            m=b._split(u,l,r)
            left=a._count(chain,l,m)
            right=a._count(chain,m,r)
            if left+right!=count:
                raise ArithmeticError("split count mismatch")
            if left:
                pending.append((l,m))
            if right:
                pending.append((m,r))
        return {"status":"checkpoint","checkpoint":_checkpoint(package,pending,finished)}
    intervals=b._fiber_intervals(u,body["config"]["bits"],B,finished)
    result={"path":task["payload"],"fiber_degrees":[max(f,default=-1) for f in fiber],
            "intervals":[[pack(l),pack(r)] for l,r in intervals],"cells":a._cells(fiber,u,intervals)}
    evidence={"version":"portable-cad-result/v1","task_id":package["id"],"result":result}
    return {"status":"complete","evidence":{"id":digest(evidence),"body":evidence}}
