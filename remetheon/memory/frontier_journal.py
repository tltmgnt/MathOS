"""Durable, explicitly executed frontier jobs; no background worker.

Job reports are historical diagnostics, not verified memory or authority to
admit a theorem. Single trusted writer, as in the existing memory layer.
"""
import json
from itertools import islice

from remetheon.memory.registry import xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _key
from remetheon.memory.research_frontier import (
    explore_frontier, MAX_SEEDS, MAX_EVALUATIONS, MAX_PAIR_CHECKS, MAX_DEPTH,
)

MAX_JOBS = 64
MAX_REPORT_BYTES = 4_000_000


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class FrontierJournal:
    def __init__(self, knowledge):
        self.knowledge = knowledge
        self.db = knowledge.memory.db
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS xor_frontier_job_v1("
                "id TEXT PRIMARY KEY, request TEXT NOT NULL,"
                "status TEXT NOT NULL CHECK(status IN ('queued','complete')),"
                "report TEXT, report_hash TEXT)")

    def enqueue(self, seeds, *, max_evaluations=MAX_EVALUATIONS,
                max_pair_checks=MAX_PAIR_CHECKS, max_depth=MAX_DEPTH):
        for v, cap in ((max_evaluations, MAX_EVALUATIONS),
                       (max_pair_checks, MAX_PAIR_CHECKS), (max_depth, MAX_DEPTH)):
            if type(v) is not int or not 1 <= v <= cap:
                raise ValueError("frontier budget")
        raw = list(islice(seeds, MAX_SEEDS + 1))
        if not 1 <= len(raw) <= MAX_SEEDS:
            raise ValueError("seed count")
        normalized = []
        for seed in raw:
            p = xor_problem(seed)
            p["axioms"] = sorted(p["axioms"], key=_key)
            # Keep display IDs in the job identity for provenance.
            p["id"] = seed["id"]
            normalized.append(p)
        request = _json({"seeds": normalized, "max_evaluations": max_evaluations,
                         "max_pair_checks": max_pair_checks, "max_depth": max_depth})
        jid = _h(request)
        with self.db:
            if self.db.execute("SELECT 1 FROM xor_frontier_job_v1 WHERE id=?", (jid,)).fetchone():
                return jid
            if self.db.execute("SELECT COUNT(*) FROM xor_frontier_job_v1").fetchone()[0] >= MAX_JOBS:
                raise ValueError("frontier journal full")
            self.db.execute("INSERT INTO xor_frontier_job_v1 VALUES (?,?,'queued',NULL,NULL)",
                            (jid, request))
        return jid

    def jobs(self):
        return [{"id": jid, "status": status} for jid, status in self.db.execute(
            "SELECT id,status FROM xor_frontier_job_v1 ORDER BY id LIMIT ?", (MAX_JOBS,))]

    def run_next(self):
        """Explicit synchronous execution of one queued job, with bounded search.

        No lemma admission or persistent route feedback. A failure leaves the
        job queued; retry recomputes from the current library, not a saved
        candidate-level search state.
        """
        row = self.db.execute("SELECT id,request FROM xor_frontier_job_v1 "
                              "WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
        if row is None:
            return None
        jid, request = row
        if _h(request) != jid:
            raise ValueError("frontier request integrity failure")
        config = json.loads(request)
        report = explore_frontier(self.knowledge, **config, metacognition=True)
        payload = _json(report)
        if len(payload.encode("utf-8")) > MAX_REPORT_BYTES:
            raise ValueError("frontier report size limit")
        with self.db:
            cur = self.db.execute("UPDATE xor_frontier_job_v1 SET status='complete',"
                                  "report=?,report_hash=? WHERE id=? AND status='queued'",
                                  (payload, _h(payload), jid))
            if cur.rowcount != 1:
                raise RuntimeError("frontier job changed during execution")
        return {"id": jid, "summary": report["summary"]}

    def read_report(self, jid):
        row = self.db.execute("SELECT status,report,report_hash FROM xor_frontier_job_v1 "
                              "WHERE id=?", (jid,)).fetchone()
        if row is None or row[0] != "complete":
            return None
        _, payload, digest = row
        if (type(payload) is not str or len(payload.encode("utf-8")) > MAX_REPORT_BYTES
                or _h(payload) != digest):
            raise ValueError("frontier report integrity failure")
        return json.loads(payload)
