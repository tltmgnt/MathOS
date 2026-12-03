"""Portable dynamics evidence packets; proof recipes are never trusted on import.

Exact packets require no discovery database. Kernel packets additionally
carry a complete native proof closure and are reconstructed in a new store.
This is a developer reproduction path, not external independent evaluation.
"""
import json

from remetheon.memory.theorem_memory import (
    MATHLIB_PROFILE, ReplayFailure, TheoremMemory, _contract, _dependencies, _digest, _id, _json,
)
from remetheon.memory.portable_theorems import export_records, import_records
from remetheon.memory.proof_dependency_audit import audit
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import unified_dynamics as u
from mathos.research.replay_audit_status import audit_failure


def _require(ok,message):
    if not ok:
        raise ValueError(message)


def _packet(j,item,proof):
    payload={"version":"portable-dynamics-evidence/v1","job":j,
             "certificate":item,"proof":proof}
    return json.loads(_json({**payload,"digest":_digest(payload)}))


def _records(proof):
    _require(type(proof) is dict and set(proof)=={"root","goal","records"},
             "invalid portable proof")
    root=_id(proof["root"])
    _id(proof["goal"])
    _require(type(proof["records"]) is list and bool(proof["records"]),
             "nonempty proof closure required")
    seen={}
    for record in proof["records"]:
        charge_work(1)
        _require(type(record) is dict and set(record)=={"id","body"},"invalid record")
        rid=_id(record["id"])
        body=record["body"]
        _require(type(body) is dict and set(body)=={"version","profile","graph","recipe","dependencies"},
                 "invalid record body")
        charge_work(len(_json(body))+1)
        _require(body["version"]=="theorem-memory/v1" and body["profile"]==MATHLIB_PROFILE
                 and _digest(body)==rid and _dependencies(body["recipe"])==body["dependencies"],
                 "record identity mismatch")
        _contract(body["profile"],body["graph"])
        _require(rid not in seen and all(dep in seen for dep in body["dependencies"]),
                 "duplicate or out-of-order proof record")
        seen[rid]=body
    _require(root in seen and _contract(MATHLIB_PROFILE,seen[root]["graph"])["id"]==proof["goal"],
             "root goal mismatch")
    reachable=set()
    pending=[root]
    while pending:
        charge_work(1)
        rid=pending.pop()
        if rid not in reachable:
            reachable.add(rid)
            pending.extend(seen[rid]["dependencies"])
    _require(reachable==set(seen),"extraneous proof records")
    return seen[root]


def _validate(packet,work_cap):
    _require(type(packet) is dict and set(packet)=={"version","job","certificate","proof","digest"},
             "invalid packet shape")
    charge_work(len(_json(packet))+1)
    payload={k:v for k,v in packet.items() if k!="digest"}
    _require(packet["version"]=="portable-dynamics-evidence/v1"
             and packet["digest"]==_digest(payload),"packet digest mismatch")
    j,item=packet["job"],packet["certificate"]
    kind,_,_=u._unwrap(j,item)
    checked=u.verify(j,item,work_cap=work_cap)
    if checked["status"]!=u._KINDS[kind][3]:
        return checked,None
    root=None if packet["proof"] is None else _records(packet["proof"])
    return {"status":"exact_certificate_checked","native_status":checked["status"],
            "packet":packet["digest"],"proof_present":root is not None},root


def _failure(exc):
    if isinstance(exc,ResourceLimitError):
        return {"status":"deferred","reason":"resource_limit"}
    if isinstance(exc,ReplayFailure):
        return {"status":"replay_unconfirmed","checker_status":exc.report.get("status","unknown")}
    return {"status":"rejected","reason":str(exc)}


def export_packet(memory,j,item,*,kernel=False,work_cap,check_cap=0):
    """Fresh source verification; exact export does not use source memory."""
    if type(kernel) is not bool:
        raise ValueError("kernel flag must be boolean")
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            checked,_=_validate(_packet(j,item,None),work_cap)
            result=checked
            if checked["status"]=="exact_certificate_checked":
                proof=None
                if kernel:
                    _require(memory is not None and not memory.db.in_transaction,"idle source memory required")
                    native=u.prove(memory,j,item,work_cap=work_cap,check_cap=check_cap)
                    if native["status"]!=u._KINDS[j["kind"]][4]:
                        return {**native,"usage":grant.snapshot()}
                    root=native["proof"]
                    inspection=audit(memory,[root],work_cap=work_cap,check_cap=0)
                    blocked=audit_failure(inspection["reports"][0],"structural_only")
                    if blocked is not None:
                        return {**blocked,"usage":grant.snapshot()}
                    records=[]
                    for row in export_records(memory,root):
                        charge_work(len(_json(row))+1)
                        records.append(row)
                    proof={"root":root,"goal":native["goal"],"records":records}
                    _records(proof)
                packet=_packet(j,item,proof)
                result={"status":"exported","packet":packet,
                        "assurance":"source_kernel_replayed" if kernel else "exact_certificate"}
        except (ResourceLimitError,ReplayFailure,*u._ERRORS) as exc:
            result=_failure(exc)
        usage=grant.snapshot()
    return {**result,"usage":usage}


def verify_packet(packet,*,work_cap):
    """Standalone exact check; included proof recipes are structurally checked only."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            result,_=_validate(packet,work_cap)
        except (ResourceLimitError,ReplayFailure,*u._ERRORS) as exc:
            result=_failure(exc)
        usage=grant.snapshot()
    return {**result,"usage":usage}


def reproduce(packet,*,work_cap,check_cap,mathlib_root=None,timeout=None):
    """Reconstruct in a fresh isolated memory, independently of source history.

    Native regeneration binds the packet's proof root to the actual certificate,
    not merely to a well-formed but unrelated proof recipe. No imported record
    survives this operation. A fresh database does not imply a different kernel
    implementation or independent external validation.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            checked,body=_validate(packet,work_cap)
            result=checked
            if checked["status"]=="exact_certificate_checked":
                if body is None:
                    result={**checked,"status":"exact_reproduced","assurance":"native_exact_not_kernel"}
                else:
                    with _fresh_memory(mathlib_root,timeout) as memory:
                        j,item,proof=packet["job"],packet["certificate"],packet["proof"]
                        native=u.prove(memory,j,item,work_cap=work_cap,check_cap=check_cap)
                        if native["status"]!=u._KINDS[j["kind"]][4]:
                            return {**native,"usage":grant.snapshot()}
                        _require(native["proof"]==proof["root"] and native["goal"]==proof["goal"],
                                 "portable proof does not bind native certificate")
                    # Import into a second empty database, so regeneration cannot
                    # mask an incomplete portable recipe closure.
                    with _fresh_memory(mathlib_root,timeout) as receiving:
                        replay=import_records(receiving,proof["records"],proof["root"],
                                              body["graph"],body["profile"])
                        _require(replay["id"]==proof["root"] and replay["record"]==body
                                 and replay["evidence"]["status"]=="kernel_checked",
                                 "receiving proof mismatch")
                        report=audit(receiving,[proof["root"]],work_cap=work_cap,check_cap=check_cap)
                        blocked=audit_failure(report["reports"][0],"kernel_checked")
                        if blocked is not None:
                            return {**blocked,"usage":grant.snapshot()}
                        result={"status":"kernel_reproduced","root":proof["root"],"goal":proof["goal"],
                                "packet":packet["digest"],"audit_digest":report["digest"],
                                "native_status":native["status"],
                                "assurance":"native_kernel_scope_not_analytic_refinement"}
        except (ResourceLimitError,ReplayFailure,*u._ERRORS) as exc:
            result=_failure(exc)
        usage=grant.snapshot()
    return {**result,"usage":usage}


from contextlib import contextmanager


@contextmanager
def _fresh_memory(mathlib_root,timeout):
    memory=TheoremMemory(":memory:",mathlib_root=mathlib_root,timeout=timeout)
    try:
        yield memory
    finally:
        memory.close()
