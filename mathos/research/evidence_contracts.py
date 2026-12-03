"""Versioned claim/evidence/result envelopes for existing replay engines.

The envelopes bind the exact claim, source label and candidate. Structural
validation never grants mathematical assurance; only replay with a trusted
backend does. Source SHA is supplied metadata, not remote attestation.
No signature, external independence or novelty claim is implied.
"""
import json
import re

from remetheon.memory.theorem_memory import _contract, _digest, _json, ReplayFailure
from remetheon.proof_analysis.research_cost import limit_discovery_cost, charge_work, charge_check
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import domain_router

_HEX = re.compile(r"[0-9a-f]{64}")
_SHA = re.compile(r"[0-9a-f]{40}")


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _fields(value, fields):
    _require(type(value) is dict and set(value)==set(fields), "invalid envelope fields")


def _id(value):
    _require(type(value) is str and _HEX.fullmatch(value), "invalid content identity")


def _seal(body):
    body=json.loads(_json(body))
    return {**body,"id":_digest(body)}


def _unseal(envelope, fields, version):
    _fields(envelope, {*fields,"id","version"})
    _id(envelope["id"])
    body={k:v for k,v in envelope.items() if k!="id"}
    _require(body["version"]==version and _digest(body)==envelope["id"],
             "unsupported version or content identity mismatch")
    return body


def claim(kind, target, *, source_sha):
    """Create an exact theorem or domain-observation claim."""
    if kind=="theorem":
        _fields(target, {"profile","graph"})
        target_id=_contract(target["profile"],target["graph"])["id"]
    elif kind=="domain":
        target_id=domain_router.obligation_id(target)
    else:
        raise ValueError("unsupported claim kind")
    _require(type(source_sha) is str and _SHA.fullmatch(source_sha),"invalid source SHA")
    return _seal({"version":"mathos-claim/v1","kind":kind,"target":target,
                  "target_id":target_id,"source_sha":source_sha})


def validate_claim(packet):
    _unseal(packet,{"kind","target","target_id","source_sha"},"mathos-claim/v1")
    _require(claim(packet["kind"],packet["target"],source_sha=packet["source_sha"])==packet,
             "claim target mismatch")
    return packet


def evidence(packet, candidate):
    """Bind a theorem record ID or a domain certificate to a claim.

    This is candidate evidence, not a successful verification report.
    """
    validate_claim(packet)
    if packet["kind"]=="theorem":
        _id(candidate)
    else:
        candidate=domain_router._data(candidate)
    return _seal({"version":"mathos-evidence/v1","claim":packet["id"],
                  "kind":packet["kind"],"candidate":candidate})


def validate_evidence(packet, item):
    _unseal(item,{"claim","kind","candidate"},"mathos-evidence/v1")
    _require(evidence(packet,item["candidate"])==item,"evidence claim mismatch")
    return item


def _result(packet,item,status,assurance,observation):
    return _seal({"version":"mathos-result/v1","claim":packet["id"],
                  "evidence":item["id"],"status":status,
                  "assurance":assurance,"observation":observation})


def validate_result(packet,item,result):
    """Check structure and binding only; recheck_result is the assurance gate."""
    validate_evidence(packet,item)
    _unseal(result,{"claim","evidence","status","assurance","observation"},
            "mathos-result/v1")
    _require(result["claim"]==packet["id"] and result["evidence"]==item["id"],
             "result target mismatch")
    status,assurance=result["status"],result["assurance"]
    if packet["kind"]=="theorem" and status=="proved":
        _require(assurance=="kernel_checked" and result["observation"]==packet["target_id"],
                 "invalid theorem result")
    elif packet["kind"]=="domain" and status in ("resolved","inconclusive"):
        _require(assurance=="domain_replayed_not_kernel","invalid domain assurance")
    else:
        _require(status in ("deferred","rejected","unavailable") and assurance=="none"
                 and result["observation"] is None,"invalid unresolved result")
    return result


def replay(packet,item,*,memory=None,work_cap,check_cap):
    """Check exact evidence via its own engine, returning a new result envelope."""
    validate_evidence(packet,item)
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            charge_work(1)
            if packet["kind"]=="theorem":
                if memory is None:
                    result=_result(packet,item,"unavailable","none",None)
                else:
                    target=packet["target"]
                    checked=memory.replay(item["candidate"])
                    record=checked["record"]
                    expected=_contract(target["profile"],target["graph"])
                    _require(checked["id"]==item["candidate"] and
                             _digest(record)==item["candidate"] and
                             record["profile"]==target["profile"] and record["graph"]==target["graph"]
                             and checked["evidence"].get("status")=="kernel_checked"
                             and all(checked["evidence"].get(k)==v for k,v in expected.items()),
                             "exact theorem replay mismatch")
                    result=_result(packet,item,"proved","kernel_checked",expected["id"])
            else:
                charge_check()
                checked=domain_router.verify(packet["target"],item["candidate"])
                if checked is None:
                    result=_result(packet,item,"rejected","none",None)
                else:
                    _require(checked["obligation"]==packet["target_id"] and
                             checked["assurance"]=="domain_replayed_not_kernel"
                             and type(checked["resolved"]) is bool,"domain replay mismatch")
                    result=_result(packet,item,"resolved" if checked["resolved"] else "inconclusive",
                                   "domain_replayed_not_kernel",checked["observation"])
        except ResourceLimitError:
            result=_result(packet,item,"deferred","none",None)
        except ReplayFailure as exc:
            status=exc.report.get("status")
            result=_result(packet,item,status if status in ("deferred","rejected","unavailable")
                           else "rejected","none",None)
        except (ValueError,TypeError,KeyError):
            result=_result(packet,item,"rejected","none",None)
        usage=allowance.snapshot()
    return {"result":validate_result(packet,item,result),"usage":usage}


def recheck_result(packet,item,previous,*,memory=None,work_cap,check_cap):
    """A historic positive result is usable only if fresh replay reproduces it."""
    validate_result(packet,item,previous)
    fresh=replay(packet,item,memory=memory,work_cap=work_cap,check_cap=check_cap)
    return {**fresh,"matches_previous":fresh["result"]==previous,
            "fresh_positive":fresh["result"]["status"] in ("proved","resolved")}
