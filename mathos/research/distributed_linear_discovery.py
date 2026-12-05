"""Portable authenticated linear-discovery jobs over exact certificate replay.

Separate local coordinator; workers exchange data-only files over an
operator-managed transport. No hosted service, automatic provisioning or
distributed consensus. Worker keys are configured out of band.
"""
import json
import sqlite3
import secrets
from contextlib import contextmanager

from remetheon.memory.theorem_memory import _digest, _json, _id
from mathos.research import authenticated_exchange as auth
from mathos.research import managed_workers as policy
from mathos.research import external_linear_certificates as linear

REQUEST="mathos-linear-discovery-request/v1"
RESPONSE="mathos-linear-discovery-response/v1"


def require(ok,message):
    if not ok:
        raise ValueError(message)


def _request(envelope,worker,key,now):
    policy._size(envelope)
    body=auth._open(policy._secret(key),REQUEST,envelope)
    require(set(body)=={"version","worker","nonce","issued","expires","job","system","timeout_ms"}
            and body["version"]=="linear-discovery/v1" and body["worker"]==policy._worker(worker),
            "invalid linear discovery request")
    _id(body["nonce"])
    require(type(body["issued"]) is int and type(body["expires"]) is int
            and 0<body["expires"]-body["issued"]<=policy.MAX_LEASE_SECONDS
            and body["issued"]<=now<body["expires"],"invalid or expired request")
    require(type(body["timeout_ms"]) is int and 0<body["timeout_ms"]<=1000*policy.MAX_LEASE_SECONDS,
            "invalid solver timeout")
    linear._read(body["system"])
    require(_digest(body["system"])==body["job"],"wrong problem identity")
    return body


def respond(envelope,worker,key,*,now=None,producer=linear.z3_candidate):
    """Produce a signed candidate or explicit unresolved reply, not evidence."""
    body=_request(envelope,worker,key,policy._clock(now))
    result=producer(body["system"],timeout_ms=body["timeout_ms"])
    candidate=result["certificate"] if result.get("status")=="candidate" else None
    reply=auth._seal(key,RESPONSE,{"request":_digest(body),"worker":worker,
                                 "nonce":body["nonce"],"candidate":candidate})
    policy._size(reply)
    return reply


class LinearDiscovery:
    def __init__(self,path,keys):
        require(type(keys) is dict and bool(keys),"worker keys required")
        self.keys={policy._worker(w):policy._secret(k) for w,k in keys.items()}
        require(len(set(self.keys.values()))==len(self.keys),"distinct worker keys required")
        self.db=sqlite3.connect(path,isolation_level=None,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS linear_discovery_job (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT UNIQUE NOT NULL, system TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'queued', worker TEXT,
            nonce TEXT, request TEXT, expires INTEGER, fingerprint TEXT,
            attempts INTEGER NOT NULL DEFAULT 0, candidate TEXT,
            evidence TEXT
        );
        CREATE INDEX IF NOT EXISTS linear_discovery_ready
            ON linear_discovery_job(state,seq);
        CREATE TABLE IF NOT EXISTS linear_discovery_withdrawn (
            id TEXT PRIMARY KEY
        );
        """)

    def close(self):
        self.db.close()

    @contextmanager
    def _write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _key(self,worker):
        key=self.keys.get(policy._worker(worker))
        require(key is not None,"worker unavailable")
        return key

    def submit(self,system):
        linear._read(system)
        rid=_digest(system)
        with self._write():
            self.db.execute("INSERT OR IGNORE INTO linear_discovery_job(id,system) VALUES (?,?)",
                            (rid,_json(system)))
            require(self.db.execute("SELECT system FROM linear_discovery_job WHERE id=?",(rid,)).fetchone()==(_json(system),),
                    "stored problem mismatch")
        return rid

    def issue(self,worker,*,lifetime=300,timeout_ms=10000,now=None):
        key=self._key(worker)
        now=policy._clock(now)
        require(type(lifetime) is int and 1<=lifetime<=policy.MAX_LEASE_SECONDS,
                "invalid lease lifetime")
        require(type(timeout_ms) is int and 0<timeout_ms<=1000*lifetime,
                "invalid solver timeout")
        fp=policy._fingerprint(key)
        with self._write():
            # A changed/removed key cannot complete an old lease. Its task
            # remains recoverable by ordinary expiration.
            active=self.db.execute("""SELECT 1 FROM linear_discovery_job
                WHERE state='leased' AND worker=? AND expires>?""",(worker,now)).fetchone()
            require(active is None,"worker already leased")
            row=self.db.execute("""SELECT id,system FROM linear_discovery_job
                WHERE state='queued' OR (state='leased' AND expires<=?)
                ORDER BY seq LIMIT 1""",(now,)).fetchone()
            if row is None:
                return None
            rid,raw=row
            system=json.loads(raw)
            require(_digest(system)==rid,"stored problem mismatch")
            nonce=secrets.token_hex(32)
            body={"version":"linear-discovery/v1","worker":worker,"nonce":nonce,
                  "issued":now,"expires":now+lifetime,"job":rid,
                  "system":system,"timeout_ms":timeout_ms}
            envelope=auth._seal(key,REQUEST,body)
            _request(envelope,worker,key,now)
            self.db.execute("""UPDATE linear_discovery_job SET state='leased',
                worker=?,nonce=?,request=?,expires=?,fingerprint=?,
                attempts=attempts+1,candidate=NULL,evidence=NULL WHERE id=?""",
                (worker,nonce,_digest(body),body["expires"],fp,rid))
            return envelope

    def stage(self,envelope,response,worker,*,now=None):
        key=self._key(worker)
        now=policy._clock(now)
        body=_request(envelope,worker,key,now)
        policy._size(response)
        reply=auth._open(key,RESPONSE,response)
        require(set(reply)=={"request","worker","nonce","candidate"}
                and reply["request"]==_digest(body) and reply["worker"]==worker
                and reply["nonce"]==body["nonce"],"response not bound to lease")
        candidate=reply["candidate"]
        state="deferred" if candidate is None else "staged"
        with self._write():
            cur=self.db.execute("""UPDATE linear_discovery_job SET state=?,candidate=?,expires=NULL
                WHERE id=? AND state='leased' AND worker=? AND nonce=? AND request=?
                  AND fingerprint=? AND expires>?""",
                (state,None if candidate is None else _json(candidate),body["job"],
                 worker,body["nonce"],_digest(body),policy._fingerprint(key),now))
            require(cur.rowcount==1,"stale or consumed lease")
        return {"id":body["job"],"status":state}

    def accept(self,*,work_cap):
        """Replay staged candidate; denied allowance leaves it staged."""
        with self._write():
            row=self.db.execute("""SELECT id,system,candidate FROM linear_discovery_job
                WHERE state='staged' ORDER BY seq LIMIT 1""").fetchone()
            if row is None:
                return None
            rid,raw,candidate=row
            system=json.loads(raw)
            require(_digest(system)==rid,"stored problem mismatch")
            result=linear.verify(system,json.loads(candidate),work_cap=work_cap)
            if result["status"]=="deferred":
                return {"id":rid,"status":"verification_deferred","replay":result}
            state="rejected"
            evidence=None
            if result["status"]=="certificate_checked":
                eid=_digest({"problem":rid,"certificate":json.loads(candidate)})
                if not self.db.execute("SELECT 1 FROM linear_discovery_withdrawn WHERE id=?",(eid,)).fetchone():
                    state,evidence="verified",eid
            self.db.execute("UPDATE linear_discovery_job SET state=?,evidence=? WHERE id=?",
                            (state,evidence,rid))
            return {"id":rid,"status":state,"evidence":evidence,"replay":result}

    def replay(self,rid,*,work_cap):
        """Current certificate replay, not a historical status or kernel proof."""
        _id(rid)
        row=self.db.execute("""SELECT system,candidate,evidence FROM linear_discovery_job
            WHERE id=? AND state='verified'""",(rid,)).fetchone()
        require(row is not None,"no verified candidate")
        system,candidate,eid=json.loads(row[0]),json.loads(row[1]),row[2]
        require(_digest(system)==rid and _digest({"problem":rid,"certificate":candidate})==eid
                and not self.db.execute("SELECT 1 FROM linear_discovery_withdrawn WHERE id=?",(eid,)).fetchone(),
                "corrupt or withdrawn evidence")
        return linear.verify(system,candidate,work_cap=work_cap)

    def withdraw(self,rid):
        _id(rid)
        with self._write():
            row=self.db.execute("SELECT evidence FROM linear_discovery_job WHERE id=? AND state='verified'",(rid,)).fetchone()
            require(row is not None and row[0] is not None,"no verified evidence")
            self.db.execute("INSERT OR IGNORE INTO linear_discovery_withdrawn VALUES (?)",(row[0],))
            self.db.execute("UPDATE linear_discovery_job SET state='withdrawn' WHERE id=?",(rid,))

    def retry(self,rid):
        _id(rid)
        with self._write():
            cur=self.db.execute("""UPDATE linear_discovery_job SET state='queued',candidate=NULL,evidence=NULL
                WHERE id=? AND state IN ('deferred','rejected','withdrawn')""",(rid,))
            require(cur.rowcount==1,"job not retryable")

    def status(self,rid):
        _id(rid)
        row=self.db.execute("SELECT state,attempts FROM linear_discovery_job WHERE id=?",(rid,)).fetchone()
        require(row is not None,"unknown job")
        return {"id":rid,"historical_state":row[0],"attempts":row[1]}
