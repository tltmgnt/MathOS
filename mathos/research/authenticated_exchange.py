"""Authenticated portable research exchange with exact central kernel replay.

HMAC authenticates holders of per-worker pre-shared keys, not mathematical
truth. Transport, key provisioning/rotation and TLS are operator-managed.
The central store consumes a nonce before proof import (fail closed).
"""
import hashlib
import hmac
import secrets
import time

from remetheon.memory.theorem_memory import _digest, _json
from mathos.research.research_acceleration import solve_request

MAX_LIFETIME = 86400


def _key(key):
    if type(key) is not bytes or len(key) < 32:
        raise ValueError("worker secret must contain at least 32 bytes")
    return key


def _mac(key, domain, body):
    return hmac.new(_key(key), (domain + "\n" + _json(body)).encode(),
                    hashlib.sha256).hexdigest()


def _seal(key, domain, body):
    return {"body": body, "mac": _mac(key, domain, body)}


def _open(key, domain, envelope):
    if (type(envelope) is not dict or set(envelope) != {"body", "mac"}
            or type(envelope["body"]) is not dict
            or type(envelope["mac"]) is not str):
        raise ValueError("invalid authenticated envelope")
    if not hmac.compare_digest(_mac(key, domain, envelope["body"]), envelope["mac"]):
        raise ValueError("invalid worker authentication")
    return envelope["body"]


def _check_request(body, worker, now):
    if (set(body) != {"version", "worker", "nonce", "issued", "expires", "request"}
            or body["version"] != "authenticated-research/v1"
            or type(worker) is not str or not worker or body["worker"] != worker
            or type(body["nonce"]) is not str or len(body["nonce"]) != 64
            or any(c not in "0123456789abcdef" for c in body["nonce"])
            or type(body["issued"]) is not int or type(body["expires"]) is not int
            or not 0 < body["expires"] - body["issued"] <= MAX_LIFETIME
            or not body["issued"] <= now < body["expires"]):
        raise ValueError("invalid or expired worker request")
    req = body["request"]
    if (type(req) is not dict or set(req) != {"job", "body"}
            or _digest(req["body"]) != req["job"]):
        raise ValueError("invalid request identity")


def issue(agenda, job, worker, key, *, lifetime=600, now=None):
    """Central side issues a single-use, worker-bound signed task."""
    if type(lifetime) is not int or not 0 < lifetime <= MAX_LIFETIME:
        raise ValueError("invalid lease lifetime")
    now = int(time.time()) if now is None else now
    body = {"version": "authenticated-research/v1", "worker": worker,
            "nonce": secrets.token_hex(32), "issued": now,
            "expires": now + lifetime, "request": agenda.request(job)}
    _check_request(body, worker, now)
    envelope = _seal(key, "mathos-worker-request/v1", body)
    with agenda.db:
        agenda.db.execute("""CREATE TABLE IF NOT EXISTS authenticated_worker_nonce (
            nonce TEXT PRIMARY KEY, request_digest TEXT NOT NULL,
            worker TEXT NOT NULL, expires INTEGER NOT NULL, consumed INTEGER NOT NULL
        )""")
        agenda.db.execute("INSERT INTO authenticated_worker_nonce VALUES (?,?,?,?,0)",
                          (body["nonce"], _digest(body), worker, body["expires"]))
    return envelope


def respond(memory, request, worker, key, *, actions, now=None):
    """Worker verifies origin before solving and signs only portable results."""
    body = _open(key, "mathos-worker-request/v1", request)
    _check_request(body, worker, int(time.time()) if now is None else now)
    packet = solve_request(memory, body["request"], actions=actions)
    if packet is None:
        return None
    return _seal(key, "mathos-worker-response/v1",
                 {"request_digest": _digest(body), "worker": worker,
                  "nonce": body["nonce"], "packet": packet})


def accept(agenda, request, response, worker, key, *, now=None):
    """Authenticate exact task, consume nonce, then independently replay proof."""
    now = int(time.time()) if now is None else now
    body = _open(key, "mathos-worker-request/v1", request)
    _check_request(body, worker, now)
    reply = _open(key, "mathos-worker-response/v1", response)
    if (set(reply) != {"request_digest", "worker", "nonce", "packet"}
            or reply["request_digest"] != _digest(body)
            or reply["worker"] != worker or reply["nonce"] != body["nonce"]):
        raise ValueError("worker reply not bound to issued task")
    with agenda.db:
        cursor = agenda.db.execute(
            """UPDATE authenticated_worker_nonce SET consumed=1
               WHERE nonce=? AND request_digest=? AND worker=?
                 AND expires>? AND consumed=0""",
            (body["nonce"], _digest(body), worker, now))
        if cursor.rowcount != 1:
            raise ValueError("unknown, expired or already consumed request")
    # The signed response is still untrusted mathematical data.
    return agenda.accept(body["request"]["job"], reply["packet"])
