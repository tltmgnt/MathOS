"""Portable exact theorem-closure replay packets (R21).

A packet is data, not executable Lean source, not a signature and not a
proof until replayed with a trusted pinned backend. Replay does not admit
records to the receiving database. Local quarantine is respected.
"""
import json
import re

from remetheon.memory.theorem_memory import (
    _contract, _dependencies, _digest, _json, INIT_PROFILE, MATHLIB_PROFILE,
    ReplayFailure,
)
from remetheon.memory.mathlib_adapter import MATHLIB_REV
from mathos.research.lean_first import ALLOWED_AXIOMS, VERSION_RE
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_HEX = re.compile(r"[0-9a-f]{64}")
_SHA = re.compile(r"[0-9a-f]{40}")


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _identity(value, pattern=_HEX):
    _require(type(value) is str and pattern.fullmatch(value), "invalid identity")


def _audit(body, report):
    claim = _contract(body["profile"], body["graph"])
    _require(report.get("status") == "kernel_checked" and
             all(report.get(k) == v for k,v in claim.items()), "wrong kernel goal")
    source = report.get("source_sha256")
    _identity(source)
    version = report.get("lean_version")
    _require(type(version) is str and VERSION_RE.match(version), "wrong Lean version")
    axioms = report.get("transitive_axioms")
    _require(type(axioms) is list and all(type(a) is str and a in ALLOWED_AXIOMS for a in axioms)
             and axioms == sorted(set(axioms)), "invalid axiom audit")
    result = {"goal_id":claim["id"],"source_sha256":source,
              "lean_version":version,"transitive_axioms":axioms}
    if body["profile"] == MATHLIB_PROFILE:
        _require(report.get("mathlib_revision") == MATHLIB_REV, "wrong Mathlib revision")
        _identity(report.get("manifest_sha256"))
        result.update(mathlib_revision=MATHLIB_REV, manifest_sha256=report["manifest_sha256"])
    return result


def _seal(body):
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def validate_packet(packet):
    """Validate exact closure, topology, record identities and audit metadata."""
    _require(type(packet) is dict and set(packet)==
             {"version","root","declared_source_sha","records","id"}, "invalid packet fields")
    _identity(packet["id"])
    _identity(packet["root"])
    _identity(packet["declared_source_sha"],_SHA)
    _require(packet["version"]=="mathos-kernel-replay/v1" and
             _digest({k:v for k,v in packet.items() if k!="id"})==packet["id"],
             "packet identity or version mismatch")
    records=packet["records"]
    _require(type(records) is list and bool(records),"missing closure")
    known={}
    for row in records:
        charge_work(1)
        _require(type(row) is dict and set(row)=={"id","body","audit"},"invalid record fields")
        rid,body,attestation=row["id"],row["body"],row["audit"]
        _identity(rid)
        _require(rid not in known and type(body) is dict and set(body)==
                 {"version","profile","graph","recipe","dependencies"}
                 and body["version"]=="theorem-memory/v1" and _digest(body)==rid,
                 "invalid or duplicate record")
        _require(body["profile"] in (INIT_PROFILE,MATHLIB_PROFILE)
                 and _dependencies(body["recipe"])==body["dependencies"]
                 and all(d in known and known[d]["profile"]==body["profile"]
                         for d in body["dependencies"]), "invalid dependency order or profile")
        claim=_contract(body["profile"],body["graph"])
        _require(type(attestation) is dict,"invalid audit metadata")
        _require(attestation.get("goal_id")==claim["id"],"wrong recorded goal identity")
        synthetic={**claim,**attestation,"status":"kernel_checked"}
        _require(_audit(body,synthetic)==attestation,"invalid recorded audit")
        known[rid]=body
    _require(records[-1]["id"]==packet["root"],"root is not last")
    reached=set()
    pending=[packet["root"]]
    while pending:
        rid=pending.pop()
        if rid not in reached:
            reached.add(rid)
            pending.extend(known[rid]["dependencies"])
    _require(reached==set(known),"unrelated record in closure")
    return packet


def export_packet(memory,rid,*,source_sha,work_cap,check_cap):
    """Freshly replay all reachable records before export."""
    _identity(rid)
    _identity(source_sha,_SHA)
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            resolved=memory._resolve([rid])
            records=[]
            for identity,item in resolved.items():
                charge_work(1)
                records.append({"id":identity,"body":item["record"],
                                "audit":_audit(item["record"],item["evidence"])})
            packet=_seal({"version":"mathos-kernel-replay/v1","root":rid,
                          "declared_source_sha":source_sha,"records":records})
            validate_packet(packet)
            result={"status":"kernel_packet_exported","packet":packet}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,KeyError,TypeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def replay_packet(memory,packet,*,work_cap,check_cap):
    """Replay into a trusted verifier, without storing imported records.

    Exact regenerated goal, source hash, pinned environment and axiom
    metadata must match. No raw source from the packet is executed.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            packet=json.loads(_json(packet))
            validate_packet(packet)
            resolved={}
            for row in packet["records"]:
                rid,body=row["id"],row["body"]
                charge_work(1)
                _require(not memory.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?",
                                               (rid,)).fetchone(),"quarantined packet record")
                checked=memory._verify(body,resolved)
                _require(_audit(body,checked["evidence"])==row["audit"],
                         "fresh kernel audit differs from packet")
                resolved[rid]=checked
            result={"status":"kernel_packet_replayed","packet":packet["id"],
                    "root":packet["root"],"records_checked":len(resolved)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}
