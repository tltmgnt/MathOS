"""Managed, portable worker leases over the existing authenticated exchange.

Single trusted central writer. No service, transport, provider or sandbox.
Worker secrets are out-of-band high-entropy 32-byte keys; only fingerprints
are stored centrally. Mathematical acceptance is delegated to GapAgenda.
"""
import hashlib
import hmac
import re
import time

from remetheon.memory.theorem_memory import _digest, _json, _id
from mathos.research import authenticated_exchange as legacy

MAX_ACTIONS = 16
MAX_LEASE_SECONDS = 600
MAX_PACKET_BYTES = 1024 * 1024
MAX_RECORDS = 32
WORKER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
REQUEST_DOMAIN = "mathos-managed-worker-request/v1"
RESPONSE_DOMAIN = "mathos-managed-worker-response/v1"


def _worker(worker):
    if type(worker) is not str or not WORKER.fullmatch(worker):
        raise ValueError("invalid worker identity")
    return worker


def _secret(key):
    if type(key) is not bytes or len(key) != 32:
        raise ValueError("managed worker requires exactly 32 random bytes")
    return key


def _fingerprint(key):
    return hashlib.sha256(b"mathos-managed-key/v1\n" + _secret(key)).hexdigest()


def _clock(now):
    now = int(time.time()) if now is None else now
    if type(now) is not int or not 0 <= now < 2**63-MAX_LEASE_SECONDS:
        raise ValueError("invalid clock")
    return now


def _size(value):
    if len(_json(value).encode("utf-8")) > MAX_PACKET_BYTES:
        raise ValueError("managed envelope exceeds byte budget")


def _epoch(value):
    if type(value) is not int or not 1 <= value < 2**63:
        raise ValueError("invalid key generation")
    return value


def _actions(value):
    if type(value) is not int or not 1 <= value <= MAX_ACTIONS:
        raise ValueError("invalid signed action budget")
    return value


def _derived(key, worker, epoch, actions):
    # A managed lease never uses the operator's legacy raw key for v1 signing.
    return hmac.new(_secret(key), ("mathos-managed-inner/v1\n" + _json(
        [_worker(worker), _epoch(epoch), _actions(actions)])).encode(),
        hashlib.sha256).digest()


def _request(request, worker, key, now):
    _size(request)
    body = legacy._open(_secret(key), REQUEST_DOMAIN, request)
    if (set(body) != {"version","worker","epoch","actions","exchange"}
            or body["version"] != "managed-research/v1" or body["worker"] != _worker(worker)):
        raise ValueError("invalid managed request")
    derived = _derived(key, worker, body["epoch"], body["actions"])
    inner = legacy._open(derived, "mathos-worker-request/v1", body["exchange"])
    legacy._check_request(inner, worker, now)
    if inner["expires"] - inner["issued"] > MAX_LEASE_SECONDS:
        raise ValueError("managed lease exceeds lifetime")
    return body, inner, derived


def _packet(response):
    # Validate only size/shape before delegating mathematical validation.
    packet = response["body"]["packet"]
    if (type(packet) is not dict or type(packet.get("records")) is not list
            or not 1 <= len(packet["records"]) <= MAX_RECORDS):
        raise ValueError("managed proof packet exceeds record budget")
    _size(response)


class ManagedWorkers:
    """Central registry/leases on the authoritative agenda DB.

    Use only with the existing single-writer operating contract. A crash after
    nonce issuance but before managed lease commit leaves an unusable orphan;
    a crash after consumption never reopens a lease. Reissue explicitly.
    """
    def __init__(self, agenda):
        self.agenda, self.db = agenda, agenda.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS managed_worker_generation (
            worker TEXT NOT NULL, epoch INTEGER NOT NULL,
            fingerprint TEXT NOT NULL UNIQUE,
            active INTEGER NOT NULL CHECK(active IN (0,1)),
            PRIMARY KEY(worker,epoch)
        );
        CREATE UNIQUE INDEX IF NOT EXISTS managed_worker_active
            ON managed_worker_generation(worker) WHERE active=1;
        CREATE TABLE IF NOT EXISTS managed_worker_lease (
            nonce TEXT PRIMARY KEY, worker TEXT NOT NULL, epoch INTEGER NOT NULL,
            request_digest TEXT NOT NULL, job TEXT NOT NULL, actions INTEGER NOT NULL,
            expires INTEGER NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('issued','consumed','revoked','expired')),
            FOREIGN KEY(worker,epoch) REFERENCES managed_worker_generation(worker,epoch)
        );
        CREATE INDEX IF NOT EXISTS managed_worker_lease_state
            ON managed_worker_lease(worker,state,expires);
        """)

    def _active(self, worker, key):
        row = self.db.execute("SELECT epoch,fingerprint FROM managed_worker_generation "
                              "WHERE worker=? AND active=1", (_worker(worker),)).fetchone()
        if row is None or not hmac.compare_digest(row[1], _fingerprint(key)):
            raise ValueError("worker generation unavailable")
        return row[0]

    def register(self, worker, key):
        """New identity only; historical key fingerprints cannot be reused."""
        _worker(worker)
        fp = _fingerprint(key)
        with self.db:
            if self.db.execute("SELECT 1 FROM managed_worker_generation WHERE worker=?",
                               (worker,)).fetchone() or self.db.execute(
                    "SELECT 1 FROM managed_worker_generation WHERE fingerprint=?",(fp,)).fetchone():
                raise ValueError("worker identity or key already registered")
            self.db.execute("INSERT INTO managed_worker_generation VALUES (?,?,?,1)",
                            (worker,1,fp))
        return 1

    def _revoke_leases(self, worker):
        # Revoke the matching legacy nonce too, including any outstanding legacy
        # requests for the same worker identity. Use a distinct managed namespace.
        self.db.execute("UPDATE managed_worker_lease SET state='revoked' "
                        "WHERE worker=? AND state='issued'", (worker,))
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                           "AND name='authenticated_worker_nonce'").fetchone():
            self.db.execute("UPDATE authenticated_worker_nonce SET consumed=1 "
                            "WHERE worker=? AND consumed=0", (worker,))

    def revoke(self, worker):
        _worker(worker)
        with self.db:
            cur = self.db.execute("UPDATE managed_worker_generation SET active=0 "
                                  "WHERE worker=? AND active=1",(worker,))
            if cur.rowcount != 1:
                raise ValueError("no active worker generation")
            self._revoke_leases(worker)

    def rotate(self, worker, new_key):
        _worker(worker)
        fp = _fingerprint(new_key)
        with self.db:
            row = self.db.execute("SELECT MAX(epoch) FROM managed_worker_generation "
                                  "WHERE worker=?", (worker,)).fetchone()
            if row[0] is None or self.db.execute(
                    "SELECT 1 FROM managed_worker_generation WHERE fingerprint=?",(fp,)).fetchone():
                raise ValueError("unknown worker or reused key")
            epoch = _epoch(row[0]+1)
            self.db.execute("UPDATE managed_worker_generation SET active=0 WHERE worker=?",(worker,))
            self._revoke_leases(worker)
            self.db.execute("INSERT INTO managed_worker_generation VALUES (?,?,?,1)",
                            (worker,epoch,fp))
        return epoch

    def issue(self, job, worker, key, *, actions, lifetime=300, now=None):
        now = _clock(now)
        _id(job)
        epoch = self._active(worker,key)
        _actions(actions)
        if type(lifetime) is not int or not 1 <= lifetime <= MAX_LEASE_SECONDS:
            raise ValueError("invalid managed lease lifetime")
        with self.db:
            self.db.execute("UPDATE managed_worker_lease SET state='expired' "
                            "WHERE worker=? AND state='issued' AND expires<=?",(worker,now))
        if self.db.execute("SELECT 1 FROM managed_worker_lease WHERE worker=? AND state='issued'",
                           (worker,)).fetchone():
            raise ValueError("worker already has an active lease")
        derived = _derived(key,worker,epoch,actions)
        inner = legacy.issue(self.agenda,job,worker,derived,lifetime=lifetime,now=now)
        body = {"version":"managed-research/v1","worker":worker,"epoch":epoch,
                "actions":actions,"exchange":inner}
        request = legacy._seal(key,REQUEST_DOMAIN,body)
        _size(request)
        ib = inner["body"]
        with self.db:
            self.db.execute("INSERT INTO managed_worker_lease VALUES (?,?,?,?,?,?,?,'issued')",
                            (ib["nonce"],worker,epoch,_digest(body),job,actions,ib["expires"]))
        return request

    def accept(self, request, response, worker, key, *, now=None):
        now = _clock(now)
        active = self._active(worker,key)
        body, inner, derived = _request(request,worker,key,now)
        if body["epoch"] != active:
            raise ValueError("inactive worker generation")
        _size(response)
        reply = legacy._open(key,RESPONSE_DOMAIN,response)
        if (set(reply) != {"request_digest","exchange"}
                or reply["request_digest"] != _digest(body)):
            raise ValueError("managed response mismatch")
        # Authenticate both layers and exact nonce before consuming the managed lease.
        ib = legacy._open(derived,"mathos-worker-response/v1",reply["exchange"])
        if (set(ib) != {"request_digest","worker","nonce","packet"}
                or ib["request_digest"] != _digest(inner)
                or ib["worker"] != worker or ib["nonce"] != inner["nonce"]):
            raise ValueError("inner response mismatch")
        _packet(reply["exchange"])
        with self.db:
            cur = self.db.execute("""UPDATE managed_worker_lease SET state='consumed'
                WHERE nonce=? AND worker=? AND epoch=? AND request_digest=?
                AND job=? AND actions=? AND expires>? AND state='issued'""",
                (inner["nonce"],worker,active,_digest(body),inner["request"]["job"],
                 body["actions"],now))
            if cur.rowcount != 1:
                raise ValueError("unknown, expired or consumed managed lease")
        # Existing acceptance consumes the legacy nonce and performs central replay.
        return legacy.accept(self.agenda,body["exchange"],reply["exchange"],
                             worker,derived,now=now)


def respond(memory,request,worker,key,*,now=None):
    """Worker uses the signed action count; no caller override."""
    now = _clock(now)
    body, inner, derived = _request(request,worker,key,now)
    result = legacy.respond(memory,body["exchange"],worker,derived,
                            actions=body["actions"],now=now)
    if result is None:
        return None
    _packet(result)
    response = legacy._seal(key,RESPONSE_DOMAIN,{"request_digest":_digest(body),"exchange":result})
    _size(response)
    return response
