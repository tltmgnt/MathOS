"""Portable local affine evidence; integrity checks are not provenance."""
import hashlib
import json
import re

from remetheon.workspace_verify import verify

SCHEMA = "remetheon.workspace-evidence/1"
MAX_PACKET = 16384


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def create(proof):
    if len(canonical(proof)) > 8192:
        raise ValueError("Proof exceeds evidence budget")
    result = verify(proof)
    body = {"schema": SCHEMA, "proof": proof,
            "result_sha256": digest(result),
            "status": result["status"], "step_count": len(result["steps"])}
    return {"body": body, "digest": digest(body)}, result


def evidence(payload):
    if type(payload) is not dict:
        raise ValueError("Invalid evidence request")
    if set(payload) == {"action", "proof"} and payload["action"] == "create":
        packet, result = create(payload["proof"])
    elif set(payload) == {"action", "packet"} and payload["action"] == "replay":
        packet = payload["packet"]
        if (type(packet) is not dict or set(packet) != {"body", "digest"}
                or type(packet["digest"]) is not str or not re.fullmatch(r"[0-9a-f]{64}", packet["digest"])
                or len(canonical(packet)) > MAX_PACKET):
            raise ValueError("Invalid evidence envelope")
        body = packet["body"]
        if (type(body) is not dict or set(body) != {"schema", "proof", "result_sha256", "status", "step_count"}
                or body["schema"] != SCHEMA or digest(body) != packet["digest"]):
            raise ValueError("Evidence digest or schema mismatch")
        fresh, result = create(body["proof"])
        if canonical(fresh) != canonical(packet):
            raise ValueError("Recorded evidence differs from deterministic replay")
    else:
        raise ValueError("Unsupported evidence action")
    return {"packet": packet, "result": result, "integrity": "consistent",
            "replay": "matched-current-affine-verifier",
            "provenance": "unattested", "release_disposition": "HOLD",
            "scope": "Same local verifier replay, not independent theorem certification"}
