"""Durable leased research queue, isolated workers, and trusted admission.

SQLite coordinates local processes on a local disk. Remote workers may
exchange data-only task/result files through an external transport; this
module does not provide a network server or distributed consensus.
"""
import json
import math
import sqlite3
import time
import uuid
from contextlib import contextmanager

from remetheon.memory.adaptive_research import AdaptiveResearch, methods
from remetheon.memory.portable_theorems import export_records, import_records
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, TheoremMemory, _contract, _digest, _json,
)


def _positive(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError("expected positive finite lease")
    return value


class ResearchQueue:
    """At-least-once execution; fenced completion with expiring tokens."""

    def __init__(self, path, *, clock=time.time):
        self.db = sqlite3.connect(path, timeout=30, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.clock = clock
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS parallel_task (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT UNIQUE NOT NULL, body TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'queued',
            token TEXT, worker TEXT, expires REAL,
            attempts INTEGER NOT NULL DEFAULT 0,
            result TEXT, proof TEXT
        );
        CREATE INDEX IF NOT EXISTS parallel_ready
            ON parallel_task(state, seq);
        CREATE TABLE IF NOT EXISTS parallel_result_record (
            task TEXT NOT NULL, token TEXT NOT NULL, pos INTEGER NOT NULL,
            record TEXT NOT NULL, PRIMARY KEY(task,token,pos)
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

    def submit(self, graph, *, profile=INIT_PROFILE, method="adaptive",
               work_budget=None):
        claim = _contract(profile, graph)
        if method not in ("adaptive", *methods(profile)):
            raise ValueError("unknown research method")
        if work_budget is not None and (type(work_budget) is not int or work_budget < 1):
            raise ValueError("work budget must be a positive integer")
        body = {"graph": graph, "profile": profile, "method": method,
                "work_budget": work_budget, "goal": claim["id"]}
        rid = _digest(body)
        with self._write():
            self.db.execute("INSERT OR IGNORE INTO parallel_task(id,body) VALUES (?,?)",
                            (rid, _json(body)))
        return rid

    def _validate(self, rid, body):
        if (_digest(body) != rid or
                _contract(body["profile"], body["graph"])["id"] != body["goal"]):
            raise ValueError("corrupt task identity")
        return body

    def claim(self, worker, *, lease=300, profiles=None):
        """Atomically lease a queued task or reclaim an expired lease."""
        _positive(lease)
        if type(worker) is not str or not worker:
            raise ValueError("worker name required")
        allowed = None if profiles is None else set(profiles)
        with self._write():
            now = self.clock()
            rows = self.db.execute("""
                SELECT id,body FROM parallel_task
                WHERE state='queued' OR (state='leased' AND expires<=?)
                ORDER BY seq""", (now,))
            for rid, raw in rows:
                body = self._validate(rid, json.loads(raw))
                if allowed is not None and body["profile"] not in allowed:
                    continue
                token = uuid.uuid4().hex
                self.db.execute("""UPDATE parallel_task SET state='leased',token=?,
                    worker=?,expires=?,attempts=attempts+1,result=NULL,proof=NULL
                    WHERE id=?""", (token, worker, now+lease, rid))
                self.db.execute("DELETE FROM parallel_result_record WHERE task=?", (rid,))
                return {"id": rid, "token": token, "body": body}
        return None

    def _live(self, task):
        rid, token = task["id"], task["token"]
        row = self.db.execute("""SELECT body FROM parallel_task WHERE id=? AND
            token=? AND state='leased' AND expires>?""",
            (rid, token, self.clock())).fetchone()
        if row is None:
            raise ValueError("stale or expired research lease")
        body = self._validate(rid, json.loads(row[0]))
        if body != task["body"]:
            raise ValueError("task body mismatch")
        return body

    def renew(self, task, *, lease=300):
        _positive(lease)
        with self._write():
            self._live(task)
            self.db.execute("UPDATE parallel_task SET expires=? WHERE id=?",
                            (self.clock()+lease, task["id"]))

    def report(self, task, *, status, root=None, records=()):
        """Stage candidate records, never a verified proof. Fence each append.

        A crash during upload leaves a leased task, reclaimable after expiry.
        Upload may restart from the beginning while the same lease is live.
        """
        if status not in ("candidate", "deferred", "unresolved"):
            raise ValueError("invalid worker status")
        if (status == "candidate") != (type(root) is str and bool(root)):
            raise ValueError("candidate root required")
        rid, token = task["id"], task["token"]
        with self._write():
            self._live(task)
            self.db.execute("DELETE FROM parallel_result_record WHERE task=?", (rid,))
        for pos, record in enumerate(records):
            if status != "candidate":
                raise ValueError("only candidates may carry records")
            with self._write():
                self._live(task)
                self.db.execute("INSERT INTO parallel_result_record VALUES (?,?,?,?)",
                                (rid, token, pos, _json(record)))
        with self._write():
            self._live(task)
            self.db.execute("""UPDATE parallel_task SET state=?,result=?,expires=NULL
                WHERE id=?""", ("staged" if status=="candidate" else status, root, rid))

    def accept_next(self, memory):
        """Single trusted verifier independently imports a staged candidate.

        A verifier crash leaves the staged upload available for replay.
        Never run multiple central verifiers on the same theorem database.
        """
        row = self.db.execute("""SELECT id,body,token,result FROM parallel_task
            WHERE state='staged' ORDER BY seq LIMIT 1""").fetchone()
        if row is None:
            return None
        rid, raw, token, root = row
        body = self._validate(rid, json.loads(raw))
        def records():
            for (record,) in self.db.execute("""SELECT record FROM parallel_result_record
                WHERE task=? AND token=? ORDER BY pos""", (rid, token)):
                yield json.loads(record)
        proof = None
        try:
            item = import_records(memory, records(), root, body["graph"], body["profile"])
            proof, status = item["id"], "proved"
        except ReplayFailure as exc:
            status = ("verification_deferred" if exc.report.get("status") in
                      ("deferred", "unavailable") else "rejected")
        except (ValueError, TypeError, KeyError):
            status = "rejected"
        with self._write():
            updated = self.db.execute("""UPDATE parallel_task SET state=?,proof=?
                WHERE id=? AND token=? AND state='staged'""",
                (status, proof, rid, token)).rowcount
            if updated != 1:
                raise ValueError("staged result changed during verification")
        return {"id": rid, "status": status, "proof": proof}

    def retry(self, rid):
        """Retry worker exhaustion/deferral or central verification deferral."""
        with self._write():
            row = self.db.execute("SELECT state FROM parallel_task WHERE id=?", (rid,)).fetchone()
            if row is None or row[0] not in ("deferred","unresolved","rejected","verification_deferred"):
                raise ValueError("task is not retryable")
            state = "staged" if row[0] == "verification_deferred" else "queued"
            self.db.execute("UPDATE parallel_task SET state=? WHERE id=?", (state,rid))

    def status(self, rid, *, memory=None):
        row = self.db.execute("SELECT body,state,proof,attempts FROM parallel_task WHERE id=?",
                              (rid,)).fetchone()
        if row is None:
            raise ValueError("unknown task")
        raw, state, proof, attempts = row
        body = self._validate(rid, json.loads(raw))
        if state == "proved":
            # A persisted status is not a usable proof until fresh replay.
            if memory is None:
                state, proof = "awaiting_replay", None
            else:
                try:
                    item = memory.replay(proof)
                    claim = _contract(body["profile"], body["graph"])
                    if any(item["evidence"].get(k) != v for k,v in claim.items()):
                        raise ValueError("goal mismatch")
                except (ValueError, ReplayFailure):
                    state, proof = "verification_deferred", None
        return {"id":rid,"status":state,"proof":proof,"attempts":attempts}


def compute_task(task, memory):
    """Compute a candidate from a data-only leased task using scratch memory.

    One scratch database per worker, never the central verification store.
    Lease renewal is the caller's responsibility during long kernel calls.
    """
    body = task["body"]
    if (_digest(body) != task["id"] or
            _contract(body["profile"], body["graph"])["id"] != body["goal"]):
        raise ValueError("corrupt task identity")
    graph, profile, method = body["graph"], body["profile"], body["method"]
    proof = None
    status = "unresolved"
    if method.startswith("tactic:"):
        try:
            proof = memory.admit(graph, {"kind":"strategy","strategy":method[7:]},
                                 profile=profile)
        except ReplayFailure as exc:
            status = ("deferred" if exc.report.get("status") in
                      ("deferred","unavailable") else "unresolved")
        except ValueError:
            status = "deferred"
    else:
        session = AdaptiveResearch(memory, graph, profile=profile)
        if method == "recursive":
            budget = body["work_budget"]
            count = 0
            while budget is None or count < budget:
                event = session.plan.step()
                count += 1
                if event["status"] in ("proved","deferred","unresolved"):
                    proof, status = event.get("proof"), event["status"]
                    break
            else:
                status = "deferred"
        else:
            for event in session.run(work_budget=body["work_budget"]):
                if event["status"] in ("proved","deferred","unresolved"):
                    proof, status = event.get("proof"), event["status"]
                    break
    if proof is not None:
        return {"status":"candidate","root":proof,"records":export_records(memory,proof)}
    return {"status":status}


def execute_task(queue, task, memory):
    """Compute and stage a candidate using the local queue transport."""
    result = compute_task(task, memory)
    queue.report(task, **result)
    return result["status"]
