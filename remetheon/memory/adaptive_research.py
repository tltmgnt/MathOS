"""Persistent adaptive scheduling of reviewed proof methods.

Learning affects ordering only. A proof is usable only after the exact
TheoremMemory record and its dependencies replay through the pinned kernel.
"""
import math
import time

from remetheon.memory import general_theorem, mathlib_adapter
from remetheon.memory.proof_discovery import ProofDiscovery
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _contract, _digest, _json, _features,
)

RECURSIVE = "recursive"
RECURSIVE_OMEGA = "recursive_omega"
_POLICY = "adaptive-proof/v1"


def methods(profile):
    if profile == INIT_PROFILE:
        catalog = general_theorem.STRATEGIES
    elif profile == mathlib_adapter.PROFILE:
        catalog = mathlib_adapter.MATHLIB_STRATEGIES
    else:
        raise ValueError("unknown theorem profile")
    return (RECURSIVE, *("tactic:" + name for name in catalog))


def context(graph, profile):
    """Coarse transferable syntactic context, not a complexity estimate."""
    _contract(profile, graph)
    features = _features(graph)
    root = graph["nodes"][graph["root"]]["op"]
    # Count reachable shapes rather than using irrelevant unreachable nodes.
    algebra = any(f.startswith("const:") and f[6:] in {
        "Real", "Rat", "Complex", "Nat", "Int", "HAdd.hAdd", "HMul.hMul",
        "Nat.add", "Nat.mul", "Int.add", "Int.mul", "LE.le", "LT.lt",
    } for f in features)
    return _json({"root": root, "algebra": algebra,
                  "shape_bucket": len(features).bit_length()})


class AdaptiveResearch:
    """Single-writer adaptive research session backed by TheoremMemory.

    One step runs one reviewed tactic or one recursive-agenda step. A
    caller-controlled work budget checkpoints between steps. A deferred
    method is skipped for the rest of this round, then retryable. Histories
    are scheduling observations, not trusted theorem or falsity evidence.
    """
    def __init__(self, memory, graph, *, profile=INIT_PROFILE, recursive_policy="fifo"):
        if recursive_policy not in ("fifo", "omega"):
            raise ValueError("unknown recursive policy")
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.claim = _contract(profile, graph)
        # Copy the caller's goal so later mutation cannot alter the contract.
        import json
        self.graph = json.loads(_json(graph))
        self.context = context(self.graph, profile)
        self.catalog = methods(profile)
        if recursive_policy == "omega":
            self.catalog = (RECURSIVE_OMEGA, *self.catalog[1:])
        self.project = _digest({"policy": _POLICY if recursive_policy == "fifo" else
                                "adaptive-proof/omega-v1", "profile": profile,
                                "goal": self.claim["id"]})
        self.plan = ProofDiscovery(memory, self.graph, profile=profile)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS adaptive_project (
            id TEXT PRIMARY KEY, round INTEGER NOT NULL DEFAULT 0,
            proof TEXT
        );
        CREATE TABLE IF NOT EXISTS adaptive_attempt (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            project TEXT NOT NULL REFERENCES adaptive_project(id),
            round INTEGER NOT NULL, profile TEXT NOT NULL,
            context TEXT NOT NULL, method TEXT NOT NULL,
            outcome TEXT NOT NULL, elapsed REAL NOT NULL,
            proof TEXT
        );
        CREATE INDEX IF NOT EXISTS adaptive_project_round
            ON adaptive_attempt(project, round, method, seq);
        CREATE INDEX IF NOT EXISTS adaptive_context_method
            ON adaptive_attempt(profile, context, method, outcome);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO adaptive_project(id) VALUES (?)",
                            (self.project,))

    def _state(self):
        return self.db.execute("SELECT round,proof FROM adaptive_project WHERE id=?",
                               (self.project,)).fetchone()

    def _evidence(self, rid):
        item = self.memory.replay(rid)
        if any(item["evidence"].get(k) != v for k, v in self.claim.items()):
            raise ValueError("adaptive proof does not match the exact goal")
        return item

    def ranking(self):
        """Smoothed success estimates with an exploration bonus.

        Deferred and progress events are excluded from success/failure counts.
        Timing is reported separately: recursive steps and tactics have
        different granularity, so wall times are not used as a fair speedup.
        """
        totals = {}
        for method, outcome, count in self.db.execute("""
            SELECT method,outcome,COUNT(*) FROM adaptive_attempt
            WHERE profile=? AND context=? AND outcome IN ('proved','exhausted')
            GROUP BY method,outcome
            """, (self.profile, self.context)):
            totals.setdefault(method, {})[outcome] = count
        n = sum(sum(totals.get(m, {}).values()) for m in self.catalog)
        rows = []
        for method in self.catalog:
            counts = totals.get(method, {})
            wins, losses = counts.get("proved", 0), counts.get("exhausted", 0)
            trials = wins + losses
            mean = (wins + 1) / (trials + 2)
            bonus = math.sqrt(math.log(n + 2) / (trials + 1))
            rows.append({"method": method, "successes": wins, "failures": losses,
                         "score": mean + bonus, "estimated_success": mean})
        return sorted(rows, key=lambda row: -row["score"])

    def _record(self, round_id, method, outcome, started, proof=None):
        if proof is not None:
            self._evidence(proof)
        with self.db:
            self.db.execute("""INSERT INTO adaptive_attempt
                (project,round,profile,context,method,outcome,elapsed,proof)
                VALUES (?,?,?,?,?,?,?,?)""",
                (self.project, round_id, self.profile, self.context, method,
                 outcome, time.monotonic() - started, proof))
            if proof is not None:
                self.db.execute("UPDATE adaptive_project SET proof=? WHERE id=?",
                                (proof, self.project))
        return {"status": outcome, "method": method, "proof": proof,
                "goal": self.claim["id"], "round": round_id}

    def _attempt(self, method):
        if method in (RECURSIVE, RECURSIVE_OMEGA):
            result = (self.plan.step_omega() if method == RECURSIVE_OMEGA else
                      self.plan.step())
            status = result["status"]
            if status == "proved":
                return "proved", result["proof"]
            if status == "deferred":
                return "deferred", None
            if status == "unresolved":
                return "exhausted", None
            return "progress", None
        try:
            rid = self.memory.admit(self.graph, {"kind": "strategy",
                                    "strategy": method.removeprefix("tactic:")},
                                    profile=self.profile)
            return "proved", rid
        except ReplayFailure as exc:
            status = exc.report.get("status")
            return ("deferred" if status in ("unavailable", "deferred") else
                    "exhausted"), None
        except ValueError:
            # An invalid/quarantined recipe is unavailable, not a refutation.
            return "deferred", None

    def step(self):
        round_id, proof = self._state()
        if proof is not None:
            try:
                self._evidence(proof)
                return {"status": "proved", "proof": proof,
                        "goal": self.claim["id"], "round": round_id}
            except (ReplayFailure, ValueError):
                return {"status": "deferred", "reason": "stored proof replay failed",
                        "goal": self.claim["id"], "round": round_id}
        # Exact reuse is always checked, and is not credited as a strategy win.
        item = self.memory.reuse_exact(self.graph, profile=self.profile)
        if item is not None:
            with self.db:
                self.db.execute("UPDATE adaptive_project SET proof=? WHERE id=?",
                                (item["id"], self.project))
            return {"status": "proved", "method": "memory", "proof": item["id"],
                    "goal": self.claim["id"], "round": round_id}
        last = dict(self.db.execute("""
            SELECT a.method,a.outcome FROM adaptive_attempt a
            JOIN (SELECT method,MAX(seq) AS seq FROM adaptive_attempt
                  WHERE project=? AND round=? GROUP BY method) b ON a.seq=b.seq
            """, (self.project, round_id)))
        ranked = [r["method"] for r in self.ranking()]
        # Fairness: each available method gets a first turn before another
        # recursive step, preventing a growing agenda from starving tactics.
        available = [m for m in ranked if m not in last]
        if not available:
            available = [m for m in ranked if last.get(m) == "progress"]
        if not available:
            return {"status": "deferred" if "deferred" in last.values() else "unresolved",
                    "goal": self.claim["id"], "round": round_id}
        method = available[0]
        started = time.monotonic()
        outcome, rid = self._attempt(method)
        try:
            event = self._record(round_id, method, outcome, started, rid)
        except (ValueError, ReplayFailure):
            event = self._record(round_id, method, "deferred", started)
        # An individual defer/exhaustion is not a terminal session outcome.
        if event["status"] != "proved":
            event["outcome"] = event.pop("status")
            event["status"] = "attempted"
        return event

    def retry(self):
        """Start another round using learned priorities and newly stored facts."""
        self.plan.refresh()
        with self.db:
            self.db.execute("UPDATE adaptive_project SET round=round+1,proof=NULL WHERE id=?",
                            (self.project,))

    def history(self):
        """Stream all committed observations, in order, without a fixed cap."""
        for seq, round_id, method, outcome, elapsed, proof in self.db.execute("""
            SELECT seq,round,method,outcome,elapsed,proof FROM adaptive_attempt
            WHERE project=? ORDER BY seq""", (self.project,)):
            yield {"seq": seq, "round": round_id, "method": method,
                   "outcome": outcome, "elapsed": elapsed, "proof": proof}

    def run(self, *, work_budget=None):
        """Stop between actions on an optional caller-selected work budget."""
        if work_budget is not None and (type(work_budget) is not int or work_budget < 0):
            raise ValueError("work budget must be a nonnegative integer")
        steps = 0
        while work_budget is None or steps < work_budget:
            event = self.step()
            yield event
            steps += 1
            if event["status"] in ("proved", "deferred", "unresolved"):
                return
        yield {"status": "deferred", "reason": "work budget",
               "goal": self.claim["id"], "round": self._state()[0]}
