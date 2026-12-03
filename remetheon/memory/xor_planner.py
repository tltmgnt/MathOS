"""Bounded goal-directed selection and multi-stage composition of checked XOR rules."""
from itertools import islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _support, _key, _finish
from remetheon.memory.xor_transfer import MAX_TEMPLATES

MAX_RULE_CHECKS = 4096


def _equation(key):
    return {"variables": list(key[0]), "rhs": key[1]}


def prove_planned(knowledge, raw, *, template_ids=None, max_rule_checks=MAX_RULE_CHECKS,
                  max_depth=8, persist=False, fallback_to_cold=True):
    """Plan from actual target axioms, not from unproved intermediate assumptions.

    Exact variable names and RHS only. Select candidate rules automatically
    from the first 32 verified XOR IDs, or use an explicit bounded selection.
    Cold fallback is separate from the planner budget.
    """
    if type(max_rule_checks) is not int or not 1 <= max_rule_checks <= MAX_RULE_CHECKS:
        raise ValueError("rule check budget")
    if type(max_depth) is not int or not 1 <= max_depth <= 32:
        raise ValueError("depth budget")
    target = xor_problem(raw)
    target_id = _h(encode(XOR, target))
    if template_ids is None:
        candidates = [row[0] for row in knowledge.memory.db.execute(
            "SELECT id FROM lemma WHERE status='verified' AND family=? AND id<>? "
            "ORDER BY id LIMIT ?", (XOR, target_id, MAX_TEMPLATES + 1))]
        truncated = len(candidates) > MAX_TEMPLATES
        ids = candidates[:MAX_TEMPLATES]
    else:
        ids = list(islice(template_ids, MAX_TEMPLATES + 1))
        if len(ids) > MAX_TEMPLATES:
            raise ValueError("template limit")
        if any(type(lid) is not str for lid in ids):
            raise ValueError("invalid template ID")
        ids = sorted(set(ids) - {target_id})
        truncated = False
    goal = _key(target["conclusion"])
    known = {}
    for i, axiom in enumerate(target["axioms"]):
        known.setdefault(_key(axiom), ({i}, set(), 0))
    checks = 0
    trace = []
    rules = []

    def fallback(reason):
        result = knowledge.prove_xor(raw, reuse=False) if fallback_to_cold else {"search_calls": 0}
        return {**result, "mode": "cold" if fallback_to_cold else "unavailable",
                "source_ids": [], "plan": [], "explored_steps": len(trace),
                "rule_checks": checks, "candidate_count": len(ids),
                "candidate_truncated": truncated, "fallback_reason": reason}

    if goal in known:
        return fallback("goal_is_input_axiom")
    for lid in ids:
        item = _support(knowledge, lid)
        if item is None:
            continue
        conclusion, premises = item
        rules.append((lid, _key(conclusion), tuple(_key(eq) for eq in premises)))

    # Backward relevance closure: select rules that could establish the goal
    # or one of its unresolved premises. Cycles cannot create facts.
    needed = {goal}
    relevant = set()
    changed = True
    while changed:
        changed = False
        for i, (_, conclusion, premises) in enumerate(rules):
            if checks >= max_rule_checks:
                return fallback("rule_budget")
            checks += 1
            if i not in relevant and conclusion in needed and conclusion not in known:
                relevant.add(i)
                needed.update(p for p in premises if p not in known)
                changed = True
    if not relevant:
        return fallback("no_relevant_rules")

    # Layered forward execution of the selected rules. Every intermediate
    # carries its flattened original-row parity and source provenance.
    depth_limited = False
    while True:
        pending = {}
        for i in sorted(relevant):
            if checks >= max_rule_checks:
                return fallback("rule_budget")
            checks += 1
            lid, conclusion, premises = rules[i]
            if conclusion in known or conclusion in pending:
                continue
            if not all(p in known for p in premises):
                continue
            depth = 1 + max((known[p][2] for p in premises), default=0)
            if depth > max_depth:
                depth_limited = True
                continue
            parity, sources = set(), {lid}
            for p in premises:
                support, provenance, _ = known[p]
                parity.symmetric_difference_update(support)
                sources.update(provenance)
            pending[conclusion] = (parity, sources, depth, lid, premises)
        if not pending:
            return fallback("depth_budget" if depth_limited else "unresolved_premises")
        for conclusion, (parity, sources, depth, lid, premises) in pending.items():
            known[conclusion] = (parity, sources, depth)
            trace.append({"source_id": lid, "conclusion": _equation(conclusion),
                          "premises": [_equation(p) for p in premises],
                          "original_rows": sorted(parity), "depth": depth})
        if goal in known:
            parity, sources, depth = known[goal]
            # Only the final certificate and actual target consistency witness
            # authorize success. A cyclic or incorrect hint cannot bypass replay.
            result = _finish(knowledge, raw, target, sorted(parity), sorted(sources),
                             persist=persist, mode="planned")
            if result is None:
                return fallback("target_replay_or_consistency_failed")
            return {**result, "plan": [s for s in trace if s["source_id"] in sources],
                    "plan_depth": depth, "explored_steps": len(trace),
                    "rule_checks": checks, "candidate_count": len(ids),
                    "candidate_truncated": truncated, "fallback_reason": None}
