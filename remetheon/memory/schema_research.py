"""Persistent, opt-in contextual schema rounds sharing theorem memory.

Each round freezes its anchors before specialization. Only replayed
instances are supplied to contextual proof composition. The inventory
is fixed per generation; exhaustion is an observation, not refutation.
Trusted single-writer local use, not a hosted authorization API.
"""
import json

from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.contextual_schema import specialize_contextual, _positive_int
from remetheon.memory.theorem_memory import ReplayFailure, _contract, _digest, _id, _json
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


class SchemaResearch:
    def __init__(self, context, *, records=None, multi_anchor=True, scoped=True, limits=None, guided=False):
        if not isinstance(context, ContextualDiscovery):
            raise ValueError("expected ContextualDiscovery")
        if records is None:
            records = []
        if type(records) is not list or type(multi_anchor) is not bool or type(scoped) is not bool or type(guided) is not bool:
            raise ValueError("invalid schema research policy")
        self.context = ContextualDiscovery(context.memory, context._hypotheses,
                                           context._conclusion, profile=context.profile)
        self.memory, self.db = context.memory, context.memory.db
        budget = Budget(Limits() if limits is None else limits)
        selected = {}
        for rid in records:
            budget.tick()
            _id(rid)
            if rid not in selected and len(selected) >= budget.limits.max_nodes:
                raise ResourceLimitError("schema base record limit exceeded")
            selected[rid] = None
        self.contract = {"policy": "context-schema-round/v1", "profile": context.profile,
                         "hypotheses": self.context._hypotheses,
                         "conclusion": self.context._conclusion, "records": list(selected),
                         "multi_anchor": multi_anchor, "scoped": scoped}
        if guided:
            self.contract["policy"] = "context-schema-guided/v1"
        self.project = _digest(self.contract)
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS schema_research_project (
            id TEXT PRIMARY KEY, contract TEXT NOT NULL, generation INTEGER NOT NULL,
            round INTEGER NOT NULL, inventory TEXT NOT NULL, instances TEXT NOT NULL,
            proof TEXT
        );
        CREATE TABLE IF NOT EXISTS schema_research_attempt (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            project TEXT NOT NULL REFERENCES schema_research_project(id),
            generation INTEGER NOT NULL, round INTEGER NOT NULL, detail TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS schema_research_history
            ON schema_research_attempt(project,generation,seq);
        """)
        if self.db.execute("SELECT 1 FROM schema_research_project WHERE id=?",
                           (self.project,)).fetchone() is None:
            self._refresh(limits, initial=True)
        self._state()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("schema research requires no active transaction")

    @staticmethod
    def _ids(raw):
        ids = json.loads(raw)
        if type(ids) is not list:
            raise ValueError("invalid schema research record list")
        for rid in ids:
            _id(rid)
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate schema research record")
        return ids

    def _state(self):
        row = self.db.execute(
            "SELECT contract,generation,round,inventory,instances,proof "
            "FROM schema_research_project WHERE id=?", (self.project,)).fetchone()
        if row is None or row[0] != _json(self.contract):
            raise ValueError("schema research contract mismatch")
        _, generation, round_no, inv, pool, proof = row
        if any(type(x) is not int or x < 0 for x in (generation, round_no)):
            raise ValueError("invalid schema research checkpoint")
        if proof is not None:
            _id(proof)
        return generation, round_no, self._ids(inv), self._ids(pool), proof

    def _refresh(self, limits, *, initial=False):
        self._idle()
        budget = Budget(Limits() if limits is None else limits)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            generation = 0 if initial else self._state()[0] + 1
            inventory = []
            for rid in self.memory.schema_candidates(profile=self.context.profile):
                budget.tick()
                _id(rid)
                if len(inventory) >= budget.limits.max_nodes:
                    raise ResourceLimitError("schema inventory limit exceeded")
                inventory.append(rid)
            inventory = sorted(set(inventory))
            if initial:
                self.db.execute("INSERT INTO schema_research_project VALUES (?,?,?,0,?,'[]',NULL)",
                                (self.project, _json(self.contract), generation, _json(inventory)))
            else:
                self.db.execute("UPDATE schema_research_project SET generation=?,round=0,"
                                "inventory=?,instances='[]',proof=NULL WHERE id=?",
                                (generation, _json(inventory), self.project))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def refresh(self, *, limits=None):
        """Freeze a fresh inventory; retain all prior attempt observations."""
        self._refresh(limits)

    def _checked_record(self, rid, inventory=None):
        item = self.memory.replay(rid)
        record = item["record"]
        profile = self.context.profile
        if (record["profile"] != profile or item["id"] != rid or item["term"] is None
                or item["evidence"].get("status") != "kernel_checked"
                or any(item["evidence"].get(k) != v
                       for k, v in _contract(profile, record["graph"]).items())):
            raise ValueError("not an exact exportable record")
        if inventory is not None:
            recipe = record["recipe"]
            if (recipe["kind"] != "specialize" or recipe["function"] not in inventory
                    or record["dependencies"] != [recipe["function"]]):
                raise ValueError("instance is outside frozen schema inventory")
        return record["graph"]

    def step(self, *, limits=None, max_candidates=1000, max_attempts=1000, max_replays=1000):
        """One bounded round, with a fresh replay of every retained record.

        No automatic round ceiling. A deferred round preserves its checkpoint.
        Checked intermediate records may persist before the next checkpoint.
        Resource limits are per phase and do not bound transitive kernel work.
        """
        self._idle()
        for name, value in (("max_candidates", max_candidates), ("max_attempts", max_attempts),
                            ("max_replays", max_replays)):
            _positive_int(value, name)
        limits = Limits() if limits is None else limits
        budget = Budget(limits)
        generation, round_no, inventory, pool, proof = self._state()

        selection = []

        def compose(selected):
            if self.contract["policy"] == "context-schema-guided/v1":
                from remetheon.memory.contextual_support import prove_guided
                result = prove_guided(self.context, selected, limits=limits, max_replays=max_replays)
                selection.append(result["selection"])
                return result
            return prove_with_records(self.context, selected, limits=limits, max_replays=max_replays)

        def checkpoint(status, *, following=None, retained=None, result_proof=None, detail=None):
            report = {"project": self.project, "generation": generation,
                      "round": round_no if following is None else following,
                      "status": status, "instance_count": len(pool if retained is None else retained),
                      "detail": detail or {}}
            if selection:
                report["detail"]["selection"] = selection
            if result_proof is not None:
                report["proof"] = result_proof
            with self.db:
                self.db.execute("INSERT INTO schema_research_attempt(project,generation,round,detail)"
                                " VALUES (?,?,?,?)",
                                (self.project, generation, round_no, _json(report)))
                if following is not None:
                    self.db.execute("UPDATE schema_research_project SET round=?,instances=?,proof=? WHERE id=?",
                                    (following, _json(retained), result_proof, self.project))
            return report

        if proof is not None:
            try:
                self.context._checked(proof, self.context._conditional)
            except (ValueError, ReplayFailure):
                return checkpoint("deferred", detail={"reason": "stored_proof_replay_failed; refresh to retry"})
            return {"project": self.project, "generation": generation, "round": round_no,
                    "status": "kernel_checked", "instance_count": len(pool), "proof": proof}
        try:
            source_set = set(inventory)
            if len(inventory) > min(max_candidates, limits.max_nodes):
                raise ResourceLimitError("schema inventory limit exceeded")
            budget.tick(len(inventory))
            records = self.contract["records"]
            selected = list(dict.fromkeys(records + pool))
            if len(selected) > min(max_replays, limits.max_nodes):
                raise ResourceLimitError("schema composition pool limit exceeded")
            anchors = []
            for rid in selected:
                budget.tick()
                anchors.append(self._checked_record(rid, source_set if rid in pool else None))
            # Existing local/record search may already suffice.
            result = compose(selected)
            if result["status"] == "kernel_checked":
                self.context._checked(result["proof"], self.context._conditional)
                return checkpoint("kernel_checked", following=round_no+1, retained=pool,
                                  result_proof=result["proof"], detail={"phase": "prior_pool"})
            if result["status"] == "deferred":
                return checkpoint("deferred", detail={"reason": "prior_pool_deferred"})
            report = specialize_contextual(
                self.context, limits=limits, max_candidates=max_candidates,
                max_attempts=max_attempts, multi_anchor=self.contract["multi_anchor"],
                scoped=self.contract["scoped"], schema_records=inventory, extra_anchors=anchors)
            if report["status"] == "deferred":
                return checkpoint("deferred", detail={"reason": report["reason"],
                                  "observed_instances": [i["proof"] for i in report["instances"]]})
            known = set(pool)
            added = []
            for instance in report["instances"]:
                rid = instance["proof"]
                budget.tick()
                if rid in known:
                    continue
                self._checked_record(rid, source_set)
                if len(known) >= limits.max_nodes:
                    raise ResourceLimitError("schema instance pool limit exceeded")
                known.add(rid)
                added.append(rid)
            retained = pool + added
            selected = list(dict.fromkeys(records + retained))
            if len(selected) > min(max_replays, limits.max_nodes):
                raise ResourceLimitError("schema composition pool limit exceeded")
            if added:
                result = compose(selected)
                if result["status"] == "deferred":
                    return checkpoint("deferred", detail={"reason": "expanded_pool_deferred",
                                                          "observed_instances": added})
                if result["status"] == "kernel_checked":
                    self.context._checked(result["proof"], self.context._conditional)
                    return checkpoint("kernel_checked", following=round_no+1, retained=retained,
                                      result_proof=result["proof"], detail={"added": added})
            return checkpoint("progress" if added else "no_new_instances",
                              following=round_no+1, retained=retained,
                              detail={"added": added, "observations": report["observations"],
                                      "composition_status": result["status"]})
        except ResourceLimitError:
            return checkpoint("deferred", detail={"reason": "resource_limit"})
        except (ValueError, ReplayFailure):
            return checkpoint("deferred", detail={"reason": "record_or_candidate_replay_failed"})

    def history(self):
        """Persisted scheduling observations, not current proof evidence."""
        yield from (json.loads(detail) for (detail,) in self.db.execute(
            "SELECT detail FROM schema_research_attempt WHERE project=? ORDER BY seq",
            (self.project,)))
