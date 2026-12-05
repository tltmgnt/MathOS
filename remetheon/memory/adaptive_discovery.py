"""Bounded adaptive routing, renamed multi-stage proofs and candidate discovery.

All memory is untrusted until replayed; only target certificates authorize proof
success. Strategy feedback is session-local and affects ordering, never validity.
"""
from itertools import combinations, islice, permutations

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _support, _key, _rename, _finish
from remetheon.memory.xor_planner import prove_planned
from remetheon.memory.xor_transfer import MAX_TEMPLATES, PROVED
from remetheonx import autonomy

MAX_MAPPINGS = 4096
MAX_CHECKS = 16384


def _eq(key):
    return {"variables": list(key[0]), "rhs": key[1]}


def _ids(knowledge, target_id):
    rows = knowledge.memory.db.execute(
        "SELECT id FROM lemma WHERE status='verified' AND family=? AND id<>? "
        "ORDER BY id LIMIT ?", (XOR, target_id, MAX_TEMPLATES + 1)).fetchall()
    return [r[0] for r in rows[:MAX_TEMPLATES]], len(rows) > MAX_TEMPLATES


def renamed_plan(knowledge, raw, template_ids, *, max_mappings=MAX_MAPPINGS,
                 max_checks=MAX_CHECKS, max_depth=8, persist=False):
    """Ground checked support rules by injective renaming, then forward-chain.

    Returns an unavailable route, not a cold proof, when no checked plan succeeds.
    The partial grounded library is safe but incomplete if a budget is reached.
    """
    for value, cap in ((max_mappings, MAX_MAPPINGS), (max_checks, MAX_CHECKS),
                       (max_depth, 32)):
        if type(value) is not int or not 1 <= value <= cap:
            raise ValueError("planning budget")
    target = xor_problem(raw)
    ids = list(islice(template_ids, MAX_TEMPLATES + 1))
    if len(ids) > MAX_TEMPLATES or any(type(lid) is not str for lid in ids):
        raise ValueError("template selection")
    target_id = _h(encode(XOR, target))
    goal = _key(target["conclusion"])
    names = sorted({v for eq in target["axioms"] + [target["conclusion"]]
                    for v in eq["variables"]})
    known = {}
    for i, eq in enumerate(target["axioms"]):
        known.setdefault(_key(eq), ({i}, set(), set(), 0))
    rules = {}
    mappings = checks = 0
    truncated = False
    trace = []

    def metrics():
        return {"mapping_attempts": mappings, "rule_checks": checks,
                "grounded_rules": len(rules), "mapping_truncated": truncated}

    def unavailable(reason):
        return {"mode": "unavailable", "search_calls": 0, "reason": reason, **metrics()}

    if goal in known:
        return unavailable("goal_is_input_axiom")
    for lid in sorted(set(ids) - {target_id}):
        item = _support(knowledge, lid)
        if item is None:
            continue
        conclusion, premises = item
        variables = sorted({v for eq in premises + [conclusion] for v in eq["variables"]})
        for labels in permutations(names, len(variables)):
            if mappings >= max_mappings:
                truncated = True
                break
            mappings += 1
            mapping = dict(zip(variables, labels))
            head = _rename(conclusion, mapping)
            body = tuple(sorted(_rename(eq, mapping) for eq in premises))
            rules.setdefault((head, body), (lid, mapping))
        if truncated:
            break
    # Layering prevents cyclic rules from inventing facts. Every known fact
    # retains its original-row parity and the exact trace nodes it used.
    for depth in range(1, max_depth + 1):
        pending = {}
        for (head, body), (lid, mapping) in rules.items():
            if checks >= max_checks:
                return unavailable("rule_budget")
            checks += 1
            if head in known or head in pending or not all(p in known for p in body):
                continue
            parity, sources, nodes = set(), {lid}, set()
            for p in body:
                rows, deps, ancestry, _ = known[p]
                parity.symmetric_difference_update(rows)
                sources.update(deps)
                nodes.update(ancestry)
            pending[head] = (parity, sources, nodes, lid, mapping, body)
        if not pending:
            return unavailable("no_grounded_plan")
        for head, (parity, sources, nodes, lid, mapping, body) in pending.items():
            nodes.add(len(trace))
            trace.append({"source_id": lid, "mapping": mapping, "depth": depth,
                          "conclusion": _eq(head), "premises": [_eq(p) for p in body],
                          "original_rows": sorted(parity)})
            known[head] = (parity, sources, nodes, depth)
        if goal in known:
            parity, sources, nodes, depth = known[goal]
            result = _finish(knowledge, raw, target, sorted(parity), sorted(sources),
                             persist=persist, mode="renamed-plan")
            if result is None:
                return unavailable("target_consistency_or_replay")
            return {**result, "plan": [trace[i] for i in sorted(nodes)],
                    "plan_depth": depth, **metrics()}
    return unavailable("depth_budget")


class AdaptiveDiscovery:
    """One session of deterministic, bounded proof routing.

    Route success frequencies reorder the two optional reuse strategies.
    Cache lookup stays first; cold proof search occurs at most once per goal.
    """
    def __init__(self, knowledge):
        self.knowledge = knowledge
        self.feedback = {name: {"attempts": 0, "hits": 0}
                         for name in ("exact-plan", "renamed-plan")}

    def _order(self):
        # Beta(1,1) smoothing; ties prefer the cheaper exact-name route.
        return sorted(self.feedback, key=lambda name: (
            -(self.feedback[name]["hits"] + 1) / (self.feedback[name]["attempts"] + 2),
            name))

    def prove(self, raw, *, persist=False, max_mappings=MAX_MAPPINGS,
              max_checks=MAX_CHECKS, max_depth=8, topology=False):
        if type(topology) is not bool:
            raise ValueError("topology flag")
        target = xor_problem(raw)
        target_id = _h(encode(XOR, target))
        hit = self.knowledge.lookup(target_id)
        if hit is not None:
            return {"id": raw["id"], "status": PROVED, "proof_checked": True,
                    "novelty_established": False, "certificate_indices": hit["certificate"]["indices"],
                    "axiom_model": hit["certificate"]["axiom_model"], "lemma_id": target_id,
                    "mode": "exact-cache", "search_calls": 0, "route_attempts": []}
        ids, truncated = _ids(self.knowledge, target_id)
        attempts = []
        for route in self._order():
            if route == "exact-plan":
                result = prove_planned(self.knowledge, raw, template_ids=ids,
                                       max_depth=max_depth, persist=persist,
                                       fallback_to_cold=False)
            else:
                result = renamed_plan(self.knowledge, raw, ids, max_depth=max_depth,
                                      max_mappings=max_mappings, max_checks=max_checks,
                                      persist=persist)
            success = result.get("status") == PROVED
            self.feedback[route]["attempts"] += 1
            self.feedback[route]["hits"] += int(success)
            attempts.append({"route": route, "hit": success,
                             "rule_checks": result.get("rule_checks", 0),
                             "mapping_attempts": result.get("mapping_attempts", 0),
                             "reason": result.get("reason", result.get("fallback_reason"))})
            if success:
                return {**result, "mode": route, "route_attempts": attempts,
                        "candidate_truncated": truncated}
        if topology:
            from remetheon.memory.xor_topology import prove_gap
            result = prove_gap(self.knowledge, raw, template_ids=ids, persist=persist)
            success = result.get("status") == PROVED
            attempts.append({"route": "gap-plan", "hit": success,
                             "rule_checks": result["rule_checks"],
                             "pair_checks": result["pair_checks"],
                             "reason": result.get("reason"),
                             "frontier_feedback": result["frontier_feedback"]})
            if success:
                return {**result, "route_attempts": attempts,
                        "candidate_truncated": truncated}
        # No reuse route is allowed to call the cold solver.
        result = self.knowledge.prove_xor(raw, reuse=persist)
        return {**result, "mode": "cold", "route_attempts": attempts,
                "candidate_truncated": truncated}

    def discover(self, raw, *, limit=24, persist=False):
        """Propose distinct pairwise-XOR consequences of input axioms.

        Candidates are algebraic hints, not accepted discoveries until proof
        replay. The existing finite fragment and candidate cap apply.
        """
        if type(limit) is not int or not 1 <= limit <= 48:
            raise ValueError("candidate limit")
        target = xor_problem(raw)
        existing = {_key(eq) for eq in target["axioms"]}
        proposals = set()
        for a, b in combinations(target["axioms"], 2):
            variables = tuple(sorted(set(a["variables"]) ^ set(b["variables"])))
            key = (variables, a["rhs"] ^ b["rhs"])
            if variables and key not in existing:
                proposals.add(key)
        output = []
        for key in sorted(proposals)[:limit]:
            p = {"id": "adaptive-candidate", "axioms": target["axioms"], "conclusion": _eq(key)}
            output.append({"problem": p, "result": self.prove(p, persist=persist)})
        return output
