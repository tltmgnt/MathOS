"""Opt-in durable contextual retrieval over a trusted single-writer memory.

One generation freezes a same-profile inventory ranked by syntactic overlap,
including zero-overlap records. No persisted cursor, score or proof pointer
is proof evidence. This is a research API, not a multi-user authorization API.
"""
import json
from collections import Counter

from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.context_gap_analysis import context_gaps
from remetheon.memory.theorem_memory import ReplayFailure, _contract, _digest, _features, _id, _json
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


class ContextualResearch:
    """Resumable finite inventory-prefix search; no claim of logical completeness.

    Refresh explicitly starts a new generation including newly admitted records.
    Kernel work is not checkpointed mid-call. A checked theorem may persist
    before the next scheduling checkpoint, which is safe to retry.
    """

    def __init__(self, context, *, limits=None):
        if not isinstance(context, ContextualDiscovery):
            raise ValueError("expected ContextualDiscovery")
        self.context = ContextualDiscovery(
            context.memory, context._hypotheses, context._conclusion, profile=context.profile)
        self.memory, self.db = context.memory, context.memory.db
        self.profile = self.context.profile
        self.contract = {"policy": "context-prefix/v1", "profile": self.profile,
                         "hypotheses": self.context._hypotheses,
                         "conclusion": self.context._conclusion}
        self.project = _digest(self.contract)
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS contextual_project (
            id TEXT PRIMARY KEY, contract TEXT NOT NULL, generation INTEGER NOT NULL,
            cursor INTEGER NOT NULL, pool_size INTEGER NOT NULL, proof TEXT
        );
        CREATE TABLE IF NOT EXISTS contextual_candidate (
            project TEXT NOT NULL REFERENCES contextual_project(id),
            generation INTEGER NOT NULL, ordinal INTEGER NOT NULL,
            record TEXT NOT NULL, score INTEGER NOT NULL,
            PRIMARY KEY(project,generation,ordinal),
            UNIQUE(project,generation,record)
        );
        CREATE TABLE IF NOT EXISTS contextual_attempt (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            project TEXT NOT NULL REFERENCES contextual_project(id),
            generation INTEGER NOT NULL, cursor INTEGER NOT NULL,
            outcome TEXT NOT NULL, proof TEXT, detail TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS contextual_attempt_project
            ON contextual_attempt(project,generation,seq);
        """)
        if self.db.execute("SELECT 1 FROM contextual_project WHERE id=?",
                           (self.project,)).fetchone() is None:
            self._new_generation(limits, initial=True)
        self._state()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("contextual research requires no active transaction")

    def _state(self):
        row = self.db.execute(
            "SELECT contract,generation,cursor,pool_size,proof FROM contextual_project WHERE id=?",
            (self.project,)).fetchone()
        if row is None or row[0] != _json(self.contract):
            raise ValueError("contextual project contract mismatch")
        _, generation, cursor, size, proof = row
        if (any(type(x) is not int for x in (generation, cursor, size))
                or generation < 0 or not 0 <= cursor <= size):
            raise ValueError("corrupt contextual checkpoint")
        if proof is not None:
            _id(proof)
        return generation, cursor, size, proof

    def _new_generation(self, limits, *, initial=False):
        self._idle()
        limits = Limits() if limits is None else limits
        budget = Budget(limits)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            generation = 0 if initial else self._state()[0] + 1
            inventory = []
            for (rid,) in self.db.execute(
                    "SELECT id FROM theorem_record WHERE profile=? ORDER BY id", (self.profile,)):
                budget.tick()
                _id(rid)
                if len(inventory) >= limits.max_nodes:
                    raise ResourceLimitError("context inventory limit exceeded")
                inventory.append(rid)
            features = set()
            for graph in [*self.context._hypotheses, self.context._conclusion]:
                budget.tick(len(graph["nodes"]))
                features.update(_features(graph))
            scores = Counter()
            known = set(inventory)
            for feature in sorted(features):
                budget.tick()
                for (rid,) in self.db.execute(
                        "SELECT id FROM theorem_feature WHERE profile=? AND feature=?",
                        (self.profile, feature)):
                    budget.tick()
                    if rid in known:
                        scores[rid] += 1
            inventory.sort(key=lambda rid: (-scores[rid], rid))
            if initial:
                self.db.execute("INSERT INTO contextual_project VALUES (?,?,?,?,?,NULL)",
                                (self.project, _json(self.contract), generation, 0, len(inventory)))
            else:
                self.db.execute(
                    "UPDATE contextual_project SET generation=?,cursor=0,pool_size=?,proof=NULL WHERE id=?",
                    (generation, len(inventory), self.project))
            self.db.executemany("INSERT INTO contextual_candidate VALUES (?,?,?,?,?)",
                                ((self.project, generation, i, rid, scores[rid])
                                 for i, rid in enumerate(inventory)))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def refresh(self, *, limits=None):
        """Preserve previous attempts and inventory; reset only current generation."""
        self._new_generation(limits)

    def _prefix(self, generation, cursor, *, limits, max_replays):
        if type(max_replays) is not int or max_replays < 1:
            raise ValueError("max_replays must be positive")
        if cursor > max_replays or cursor > limits.max_nodes:
            raise ResourceLimitError("context prefix replay limit exceeded")
        rows = self.db.execute(
            "SELECT ordinal,record FROM contextual_candidate WHERE project=? AND generation=? "
            "AND ordinal<? ORDER BY ordinal", (self.project, generation, cursor)).fetchall()
        if len(rows) != cursor or any(i != row[0] for i, row in enumerate(rows)):
            raise ValueError("corrupt contextual inventory prefix")
        return [_id(row[1]) for row in rows]

    def _checkpoint(self, generation, cursor, size, outcome, *, proof=None, detail=None,
                    advance=False):
        following = cursor + 1 if advance and cursor < size else cursor
        with self.db:
            self.db.execute("INSERT INTO contextual_attempt(project,generation,cursor,outcome,proof,detail) "
                            "VALUES (?,?,?,?,?,?)",
                            (self.project, generation, cursor, outcome, proof, _json(detail or {})))
            self.db.execute("UPDATE contextual_project SET cursor=?,proof=? WHERE id=?",
                            (following, proof, self.project))
        return {"project": self.project, "generation": generation, "cursor": following,
                "pool_size": size, "status": outcome, **({"proof": proof} if proof else {}),
                "detail": detail or {}}

    def step(self, *, limits=None, max_replays=1000):
        """Attempt one prefix. Advance only after a nondeferred failed search.

        Revalidate all selected records on every step. Temporarily unavailable
        replay defers rather than dropping a record. Unusable records are logged
        and excluded. Resource failure never advances the cursor.
        """
        self._idle()
        limits = Limits() if limits is None else limits
        if type(max_replays) is not int or max_replays < 1:
            raise ValueError("max_replays must be positive")
        generation, cursor, size, proof = self._state()
        if proof is not None:
            try:
                self.context._checked(proof, self.context._conditional)
            except (ValueError, ReplayFailure):
                return {"project": self.project, "generation": generation, "cursor": cursor,
                        "pool_size": size, "status": "deferred",
                        "detail": {"reason": "stored_proof_replay_failed; refresh to retry"}}
            return {"project": self.project, "generation": generation, "cursor": cursor,
                    "pool_size": size, "status": "kernel_checked", "proof": proof}
        budget = Budget(limits)
        usable, excluded = [], {}
        try:
            prefix = self._prefix(generation, cursor, limits=limits, max_replays=max_replays)
            for rid in prefix:
                budget.tick()
                try:
                    item = self.memory.replay(rid)
                    record = item["record"]
                    if record["profile"] != self.profile:
                        raise ValueError("different profile")
                    claim = _contract(self.profile, record["graph"])
                    if (item["id"] != rid or item["term"] is None
                            or item["evidence"].get("status") != "kernel_checked"
                            or any(item["evidence"].get(k) != v for k, v in claim.items())):
                        raise ValueError("not exact exportable proof")
                    usable.append(rid)
                except ReplayFailure as exc:
                    if exc.report.get("status") in ("deferred", "unavailable"):
                        return self._checkpoint(generation, cursor, size, "deferred",
                                                detail={"reason": "candidate_replay_unavailable", "record": rid})
                    excluded[rid] = "replay_not_checked"
                except ValueError:
                    excluded[rid] = "unusable_record"
            result = prove_with_records(self.context, usable, limits=limits, max_replays=max_replays)
        except ResourceLimitError:
            return self._checkpoint(generation, cursor, size, "deferred",
                                    detail={"reason": "resource_limit"})
        detail = {"attempted_prefix": cursor, "selected_records": usable,
                  "excluded_records": excluded, "attempt_status": result["status"]}
        if result["status"] == "kernel_checked":
            rid = result["proof"]
            try:
                self.context._checked(rid, self.context._conditional)
            except (ValueError, ReplayFailure):
                return self._checkpoint(generation, cursor, size, "deferred",
                                        detail={**detail, "reason": "final_replay_failed"})
            return self._checkpoint(generation, cursor, size, "kernel_checked", proof=rid, detail=detail)
        if result["status"] == "deferred":
            return self._checkpoint(generation, cursor, size, "deferred", detail=detail)
        return self._checkpoint(generation, cursor, size,
                                "progress" if cursor < size else "pool_exhausted",
                                detail=detail, advance=True)

    def case_agenda(self, *, records=None, inferred=True):
        """Open a separate persistent scoped case tree for this context."""
        from remetheon.memory.case_research import CaseResearch
        return CaseResearch(self.context, records=records, inferred=inferred)

    def schema_agenda(self, *, records=None, multi_anchor=True, scoped=True, limits=None, guided=False):
        """Open an independent persistent schema policy for this exact context."""
        from remetheon.memory.schema_research import SchemaResearch
        return SchemaResearch(self.context, records=records, multi_anchor=multi_anchor,
                              scoped=scoped, limits=limits, guided=guided)

    def minimize(self, *, limits=None, max_trials=None, max_replays=1000):
        """Explicitly optimize the current checked proof, preserving observations.

        An unsuccessful optimization never clears the incumbent pointer.
        As with step(), a pointer is usable only after fresh replay.
        """
        from remetheon.memory.contextual_minimization import minimize_records
        self._idle()
        generation, cursor, size, proof = self._state()
        if proof is None:
            return {"project": self.project, "generation": generation, "cursor": cursor,
                    "pool_size": size, "status": "deferred",
                    "optimization_status": "no_incumbent"}
        result = minimize_records(self.context, proof, limits=limits,
                                  max_trials=max_trials, max_replays=max_replays)
        # Append an observation even when the incumbent is unavailable;
        # do not turn a failed optimization into a proof pointer update.
        with self.db:
            self.db.execute("INSERT INTO contextual_attempt(project,generation,cursor,outcome,proof,detail) "
                            "VALUES (?,?,?,?,?,?)",
                            (self.project, generation, cursor, "optimization", result.get("proof"),
                             _json(result)))
            if result["status"] == "kernel_checked":
                self.db.execute("UPDATE contextual_project SET proof=? WHERE id=?",
                                (result["proof"], self.project))
        return {"project": self.project, "generation": generation, "cursor": cursor,
                "pool_size": size, **result}

    def gap_snapshot(self, *, limits=None, max_replays=1000):
        """Read-only modeled diagnostic for the current prefix, not proof evidence."""
        self._idle()
        limits = Limits() if limits is None else limits
        generation, cursor, _, _ = self._state()
        records = self._prefix(generation, cursor, limits=limits, max_replays=max_replays)
        return context_gaps(self.memory, self.context._hypotheses, self.context._conclusion,
                            records=records, profile=self.profile, limits=limits, max_replays=max_replays)

    def history(self):
        """Return persisted scheduling observations, not theorem status."""
        yield from ({"generation": g, "cursor": c, "status": s, "proof": p, "detail": json.loads(d)}
                    for g, c, s, p, d in self.db.execute(
                        "SELECT generation,cursor,outcome,proof,detail FROM contextual_attempt "
                        "WHERE project=? ORDER BY seq", (self.project,)))
