"""Replay-gated topology and gap-directed synthesis for finite XOR knowledge.

The incidence graph is a diagnostic; only conjunctive rule firing and
statement-bound registry replay can authorize a proof.
"""
from itertools import combinations, islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _support, _key, _finish
from remetheon.memory.xor_transfer import MAX_TEMPLATES

MAX_RULE_CHECKS = 4096
MAX_PAIR_CHECKS = 4096
MAX_STEPS = 32


def _eq(key):
    return {"variables": list(key[0]), "rhs": key[1]}


def _library(knowledge, target, template_ids):
    target_id = _h(encode(XOR, target))
    if template_ids is None:
        ids = [r[0] for r in knowledge.memory.db.execute(
            "SELECT id FROM lemma WHERE status='verified' AND family=? AND id<>? "
            "ORDER BY id LIMIT ?", (XOR, target_id, MAX_TEMPLATES + 1))]
        truncated = len(ids) > MAX_TEMPLATES
        ids = ids[:MAX_TEMPLATES]
    else:
        ids = list(islice(template_ids, MAX_TEMPLATES + 1))
        if len(ids) > MAX_TEMPLATES or any(type(i) is not str for i in ids):
            raise ValueError("template selection")
        truncated = False
    rules, unavailable = [], []
    names = {v for eq in target["axioms"] + [target["conclusion"]] for v in eq["variables"]}
    outside = []
    for lid in sorted(set(ids) - {target_id}):
        support = _support(knowledge, lid)
        if support is None:
            unavailable.append(lid)
            continue
        head, body = support
        if any(v not in names for eq in body + [head] for v in eq["variables"]):
            outside.append(lid)
            continue
        rules.append((lid, _key(head), tuple(sorted(_key(eq) for eq in body))))
    return rules, unavailable, outside, truncated


def _frontier(rules, known, goal):
    """Backward relevance in the selected hypergraph, not a proof."""
    needed = {goal} - set(known)
    relevant = set()
    while True:
        previous = len(relevant)
        for i, (_, head, body) in enumerate(rules):
            if head in needed and i not in relevant:
                relevant.add(i)
                needed.update(set(body) - set(known))
        if len(relevant) == previous:
            return sorted(relevant), needed


def _graph(rules, axioms, goal):
    """Undirected simple incidence graph: beta1 = E - V + beta0.

    Direction and premise multiplicity are retained in the separate rules,
    not in these graph invariants. No higher simplices are constructed.
    """
    adj = {}
    def add(node):
        adj.setdefault(node, set())
        return node
    def link(a, b):
        adj[add(a)].add(add(b))
        adj[b].add(a)
    for key in set(axioms) | {goal}:
        add(("equation", key))
    for lid, head, body in rules:
        node = add(("rule", lid))
        for key in set(body) | {head}:
            link(node, ("equation", key))
    remaining = set(adj)
    components = 0
    while remaining:
        stack = [remaining.pop()]
        components += 1
        while stack:
            for node in adj[stack.pop()] & remaining:
                remaining.remove(node)
                stack.append(node)
    edges = sum(map(len, adj.values())) // 2
    return {"vertices": len(adj), "edges": edges, "beta0": components,
            "beta1": edges - len(adj) + components,
            "complex": "undirected simple incidence graph"}


def analyze_topology(knowledge, raw, *, template_ids=None):
    """Read-only exact-name hypergraph of replayed, in-universe support rules."""
    target = xor_problem(raw)
    rules, unavailable, outside, truncated = _library(knowledge, target, template_ids)
    axioms = {_key(eq) for eq in target["axioms"]}
    goal = _key(target["conclusion"])
    known = set(axioms)
    # Each successful pass adds at least one rule head; at most 32 heads.
    while True:
        additions = {head for _, head, body in rules if set(body) <= known} - known
        if not additions:
            break
        known.update(additions)
    relevant, needed = _frontier(rules, known, goal)
    heads = {rules[i][1] for i in relevant}
    return {"graph": _graph(rules, axioms, goal),
            "rules": [{"source_id": lid, "conclusion": _eq(head),
                       "premises": [_eq(p) for p in body]} for lid, head, body in rules],
            "grounded_equations": [_eq(k) for k in sorted(known)],
            "goal_grounded": goal in known,
            "unresolved": [_eq(k) for k in sorted(needed)],
            "unprovided_frontier": [_eq(k) for k in sorted(needed - heads)],
            "relevant_source_ids": [rules[i][0] for i in relevant],
            "unavailable_source_ids": unavailable, "out_of_universe_ids": outside,
            "candidate_truncated": truncated,
            "scope": "selected exact-name rules; grounded is not a verified target proof"}


def prove_gap(knowledge, raw, *, template_ids=None, persist=False,
              max_rule_checks=MAX_RULE_CHECKS, max_pair_checks=MAX_PAIR_CHECKS,
              max_steps=MAX_STEPS):
    """Bridge a stalled exact-name plan using checked pairwise XOR consequences.

    Does not call the cold solver. A missing premise or a cycle is a search
    hint, never an assumed fact. Final provenance is flattened to actual rows.
    """
    for value, cap in ((max_rule_checks, MAX_RULE_CHECKS),
                       (max_pair_checks, MAX_PAIR_CHECKS), (max_steps, MAX_STEPS)):
        if type(value) is not int or not 1 <= value <= cap:
            raise ValueError("gap budget")
    target = xor_problem(raw)
    goal = _key(target["conclusion"])
    rules, unavailable, outside, truncated = _library(knowledge, target, template_ids)
    known = {}
    for i, eq in enumerate(target["axioms"]):
        known.setdefault(_key(eq), (frozenset({i}), frozenset(), frozenset()))
    checks = pairs = 0
    trace, feedback = [], []

    def metrics():
        return {"rule_checks": checks, "pair_checks": pairs,
                "explored_steps": len(trace), "frontier_feedback": feedback,
                "candidate_truncated": truncated, "unavailable_source_ids": unavailable,
                "out_of_universe_ids": outside}

    def unavailable_result(reason):
        return {"mode": "unavailable", "reason": reason, "search_calls": 0, **metrics()}

    def add(head, body, lid=None):
        parity, sources, ancestry = set(), set(), set()
        for key in body:
            rows, deps, nodes = known[key]
            parity.symmetric_difference_update(rows)
            sources.update(deps)
            ancestry.update(nodes)
        if lid is not None:
            sources.add(lid)
        else:
            # The proposed bridge itself is checked, not merely the final goal.
            candidate = {"id": "gap-bridge", "axioms": target["axioms"],
                         "conclusion": _eq(head)}
            if _finish(knowledge, candidate, xor_problem(candidate), sorted(parity),
                       sorted(sources), persist=False, mode="gap-bridge") is None:
                return False
        ancestry.add(len(trace))
        trace.append({"kind": "rule" if lid is not None else "synthesized-bridge",
                      "source_id": lid, "conclusion": _eq(head),
                      "premises": [_eq(k) for k in body], "original_rows": sorted(parity)})
        known[head] = (frozenset(parity), frozenset(sources), frozenset(ancestry))
        return True

    if goal in known:
        return unavailable_result("goal_is_input_axiom")
    for _ in range(max_steps):
        relevant, needed = _frontier(rules, known, goal)
        if not relevant:
            return unavailable_result("no_relevant_rules")
        fired = False
        for i in relevant:
            if checks >= max_rule_checks:
                return unavailable_result("rule_budget")
            checks += 1
            lid, head, body = rules[i]
            if head not in known and all(p in known for p in body):
                add(head, body, lid)
                fired = True
                break
        if not fired:
            missing = needed - {goal}
            feedback.append({"missing_premises": [_eq(k) for k in sorted(missing)],
                             "grounded_count": len(known)})
            bridge = None
            for a, b in combinations(sorted(known), 2):
                if pairs >= max_pair_checks:
                    return unavailable_result("pair_budget")
                pairs += 1
                head = (tuple(sorted(set(a[0]) ^ set(b[0]))), a[1] ^ b[1])
                if head in missing and head not in known:
                    bridge = (head, (a, b))
                    break
            if bridge is None:
                return unavailable_result("unresolved_frontier")
            if not add(*bridge):
                return unavailable_result("bridge_consistency_or_replay")
        if goal in known:
            parity, sources, ancestry = known[goal]
            result = _finish(knowledge, raw, target, sorted(parity), sorted(sources),
                             persist=persist, mode="gap-plan")
            if result is None:
                return unavailable_result("target_consistency_or_replay")
            plan = [trace[i] for i in sorted(ancestry)]
            return {**result, **metrics(), "plan": plan,
                    "synthesized_bridges": sum(s["kind"] == "synthesized-bridge" for s in plan)}
    return unavailable_result("step_budget")
