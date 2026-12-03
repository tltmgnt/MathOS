"""Opt-in recursive optimization of replay-gated finite XOR proof routing.

Learned counters and structural signatures are search hints, never evidence.
No mutation of verified records, dependencies or quarantine is permitted.
"""
import json
from fractions import Fraction
from itertools import islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _support, _key, abstract_support
from remetheon.memory.xor_planner import prove_planned
from remetheon.memory.adaptive_discovery import renamed_plan
from remetheon.memory.xor_topology import prove_gap
from remetheon.memory.xor_transfer import MAX_TEMPLATES, PROVED
from remetheonx import autonomy

MAX_SCAN = 128
MAX_CANONICAL = 720
MAX_HISTORY = 1024
ROUTES = ("exact-plan", "renamed-plan", "gap-plan")


def _bounded(value, cap):
    if type(value) is not int or not 1 <= value <= cap:
        raise ValueError("optimization budget")


def select_library(knowledge, raw, *, scan_limit=MAX_SCAN):
    """Rank replayed rules by target relevance; deduplicate renamed support only.

    Exact-name routes retain structurally equivalent but differently named
    rules. An exhausted canonicalization is not treated as equivalence.
    """
    _bounded(scan_limit, MAX_SCAN)
    p = xor_problem(raw)
    target_id = _h(encode(XOR, p))
    axioms = {_key(a) for a in p["axioms"]}
    goal = _key(p["conclusion"])
    names = {v for a in p["axioms"] + [p["conclusion"]] for v in a["variables"]}
    rows = [r[0] for r in knowledge.memory.db.execute(
        "SELECT id FROM lemma WHERE status='verified' AND family=? AND id<>? "
        "ORDER BY id LIMIT ?", (XOR, target_id, scan_limit + 1))]
    truncated = len(rows) > scan_limit
    candidates, unavailable = [], []
    for lid in rows[:scan_limit]:
        item = _support(knowledge, lid)
        if item is None:
            unavailable.append(lid)
            continue
        head, body = item
        h, b = _key(head), tuple(_key(a) for a in body)
        universe = {v for a in body + [head] for v in a["variables"]}
        # Exact goal, direct grounded premises and universe overlap.
        exact_score = (int(h == goal), int(universe <= names),
                       sum(a in axioms for a in b), len(universe & names))
        # Renamed route uses only shape-compatible variable counts and RHS.
        shape_score = (int(len(universe) <= len(names)),
                       int(len(h[0]) == len(goal[0]) and h[1] == goal[1]),
                       -len(b))
        candidates.append((lid, exact_score, shape_score))
    exact = sorted(candidates, key=lambda r: (tuple(-x for x in r[1]), r[0]))
    renamed = sorted(candidates, key=lambda r: (tuple(-x for x in r[2]), r[0]))
    signatures, selected, duplicates = {}, [], []
    unknown = 0
    for lid, _, _ in renamed:
        signature = abstract_support(knowledge, lid, max_mappings=MAX_CANONICAL)
        if signature is None:
            unknown += 1
        elif signature in signatures:
            duplicates.append({"id": lid, "representative": signatures[signature]})
            continue
        else:
            signatures[signature] = lid
        selected.append(lid)
    return {"exact_ids": [r[0] for r in exact[:MAX_TEMPLATES]],
            "renamed_ids": selected[:MAX_TEMPLATES],
            "scanned": len(rows[:scan_limit]), "eligible": len(candidates),
            "scan_truncated": truncated, "exact_truncated": len(exact) > MAX_TEMPLATES,
            "renamed_truncated": len(selected) > MAX_TEMPLATES,
            "unavailable_ids": unavailable, "renamed_duplicates": duplicates,
            "canonicalization_unavailable": unknown}


class RecursiveOptimizer:
    """Persistent or ephemeral contextual route feedback, opt-in only."""
    def __init__(self, knowledge, *, persistent_feedback=False):
        if type(persistent_feedback) is not bool:
            raise ValueError("feedback flag")
        self.knowledge = knowledge
        self.persistent = persistent_feedback
        self._history = {}
        if self.persistent:
            with knowledge.memory.db:
                knowledge.memory.db.execute(
                    "CREATE TABLE IF NOT EXISTS xor_route_feedback_v1("
                    "context TEXT NOT NULL, route TEXT NOT NULL, "
                    "attempts INTEGER NOT NULL CHECK(attempts BETWEEN 0 AND 1024), "
                    "hits INTEGER NOT NULL CHECK(hits BETWEEN 0 AND attempts), "
                    "PRIMARY KEY(context,route))")

    @staticmethod
    def context(raw):
        p = xor_problem(raw)
        names = {v for a in p["axioms"] + [p["conclusion"]] for v in a["variables"]}
        # Coarse bounded features, invariant under variable renaming.
        return f"{len(names)}:{len(p['axioms'])}:{len(p['conclusion']['variables'])}"

    def history(self, context):
        if self.persistent:
            rows = self.knowledge.memory.db.execute(
                "SELECT route,attempts,hits FROM xor_route_feedback_v1 WHERE context=?",
                (context,)).fetchall()
        else:
            rows = [(r, a, h) for (c, r), (a, h) in self._history.items() if c == context]
        counts = {r: (0, 0) for r in ROUTES}
        for route, attempts, hits in rows:
            if (route in counts and type(attempts) is int and type(hits) is int
                    and 0 <= hits <= attempts <= MAX_HISTORY):
                counts[route] = (attempts, hits)
        return counts

    def _order(self, context):
        counts = self.history(context)
        return sorted(ROUTES, key=lambda r: (
            -Fraction(counts[r][1] + 1, counts[r][0] + 2), ROUTES.index(r)))

    def _record(self, context, route, hit):
        attempts, hits = self.history(context)[route]
        if attempts >= MAX_HISTORY:
            attempts, hits = attempts // 2, hits // 2
        attempts, hits = attempts + 1, hits + int(hit)
        if self.persistent:
            with self.knowledge.memory.db:
                self.knowledge.memory.db.execute(
                    "INSERT INTO xor_route_feedback_v1 VALUES (?,?,?,?) "
                    "ON CONFLICT(context,route) DO UPDATE SET "
                    "attempts=excluded.attempts,hits=excluded.hits",
                    (context, route, attempts, hits))
        else:
            self._history[context, route] = attempts, hits

    def _observe(self, context, route, result):
        """Extension point for optional route telemetry; default unchanged."""
        self._record(context, route, result.get("status") == PROVED)

    def prove(self, raw, *, persist=False, scan_limit=MAX_SCAN):
        _bounded(scan_limit, MAX_SCAN)
        p = xor_problem(raw)
        statement = encode(XOR, p)
        target_id = _h(statement)
        hit = self.knowledge.lookup(target_id)
        if hit is not None:
            cert = hit["certificate"]
            return {"id": raw["id"], "status": PROVED, "proof_checked": True,
                    "novelty_established": False, "certificate_indices": cert["indices"],
                    "axiom_model": cert["axiom_model"], "lemma_id": target_id,
                    "mode": "exact-cache", "search_calls": 0, "route_attempts": []}
        library = select_library(self.knowledge, raw, scan_limit=scan_limit)
        context = self.context(raw)
        order = self._order(context)
        attempts = []
        for route in order:
            if route == "exact-plan":
                r = prove_planned(self.knowledge, raw, template_ids=library["exact_ids"],
                                  persist=persist, fallback_to_cold=False)
            elif route == "renamed-plan":
                r = renamed_plan(self.knowledge, raw, library["renamed_ids"], persist=persist)
            else:
                r = prove_gap(self.knowledge, raw, template_ids=library["exact_ids"], persist=persist)
            success = r.get("status") == PROVED
            if success and not self.knowledge.registry.verify(
                    statement, {"indices": r["certificate_indices"],
                                "axiom_model": r["axiom_model"]}):
                raise RuntimeError("route certificate replay failed")
            self._observe(context, route, r)
            attempts.append({"route": route, "hit": success,
                             "reason": r.get("reason", r.get("fallback_reason")),
                             "rule_checks": r.get("rule_checks", 0),
                             "pair_checks": r.get("pair_checks", 0),
                             "mapping_attempts": r.get("mapping_attempts", 0)})
            if success:
                return {**r, "mode": route, "route_attempts": attempts,
                        "route_order": order, "library": library, "context": context}
        r = self.knowledge.prove_xor(raw, reuse=persist)
        return {**r, "mode": "cold", "route_attempts": attempts,
                "route_order": order, "library": library, "context": context}


def propose_repairs(knowledge, *, limit=32):
    """Read-only independently reconstructed XOR certificates for blocked records.

    Never reinstates a tombstone or edits provenance. A reconstructed proof
    is a proposal for operator review, not a recovered memory record.
    """
    _bounded(limit, MAX_TEMPLATES)
    rows = knowledge.memory.db.execute(
        "SELECT id,statement FROM lemma WHERE status='verified' AND family=? "
        "ORDER BY id LIMIT ?", (XOR, MAX_SCAN + 1)).fetchall()
    proposals = []
    blocked = 0
    for lid, statement in rows[:MAX_SCAN]:
        if knowledge.lookup(lid) is not None:
            continue
        blocked += 1
        if len(proposals) >= limit:
            continue
        item = {"id": lid, "status": "unavailable", "reinstated": False}
        try:
            if _h(statement) != lid or knowledge.registry.kind(statement) != XOR:
                raise ValueError("identity mismatch")
            p = xor_problem(json.loads(statement)["claim"])
            if encode(XOR, p) != statement:
                raise ValueError("normalization mismatch")
            r = autonomy.prove(p)
            if r["status"] == PROVED:
                equations, names = autonomy._rows(p)
                witness = next(a for a in range(1 << len(names))
                               if all(autonomy._holds(eq, a) for eq in equations))
                cert = {"indices": r["certificate_indices"], "axiom_model": witness}
                if knowledge.registry.verify(statement, cert):
                    item.update(status="reconstructed_for_review", certificate=cert,
                                statement=statement)
        except (ValueError, TypeError, KeyError, StopIteration, OverflowError):
            pass
        proposals.append(item)
    return {"proposals": proposals, "blocked_in_scan": blocked,
            "scan_truncated": len(rows) > MAX_SCAN, "proposal_truncated": blocked > limit,
            "policy": "read-only; no reinstatement or automatic dependency rewrite"}
