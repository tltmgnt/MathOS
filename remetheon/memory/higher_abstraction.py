"""Verified higher-order linear-support schemas for bounded GF(2) problems.

Schemas abstract certificate-selected premise coefficients up to row
permutation and linear isomorphism of their span. RHS bits are parameters.
A schema is a search hint, never an alternative to target certificate replay.
"""
from itertools import combinations, permutations, islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _key, _support, _finish
from remetheon.memory.xor_transfer import MAX_TEMPLATES, PROVED

MAX_ARITY = 6
MAX_SUBSETS = 4096
MAX_ROUNDS = 4
MAX_FACTS = 64


def _bound(value, cap):
    if type(value) is not int or not 1 <= value <= cap:
        raise ValueError("schema budget")


def _eq(key):
    return {"variables": list(key[0]), "rhs": key[1]}


def _kernel(rows):
    """Nonzero subsets of coefficient rows whose XOR is zero."""
    names = sorted({v for row in rows for v in row})
    index = {v: i for i, v in enumerate(names)}
    masks = [sum(1 << index[v] for v in row) for row in rows]
    sums = [0]
    for mask in masks:
        sums += [s ^ mask for s in sums]
    return tuple(i for i in range(1, len(sums)) if sums[i] == 0)


def _canonical_kernel(kernel, arity):
    # Full enumeration (at most 6!); no partial minimum is accepted.
    if not kernel:
        return ()
    best = None
    for order in permutations(range(arity)):
        moved = tuple(sorted(sum(1 << order[i] for i in range(arity) if k & (1 << i))
                             for k in kernel))
        if best is None or moved < best:
            best = moved
    return best


def linear_signature(equations):
    """Canonical dependency kernel of 2..6 normalized coefficient rows.

    Equal kernels up to row permutation imply an isomorphism between the
    row spans carrying the corresponding rows to one another. This is not
    equivalence of arbitrary theories or of affine solution sets.
    """
    rows = tuple(_key(e)[0] for e in equations)
    if not 2 <= len(rows) <= MAX_ARITY:
        raise ValueError("schema arity")
    # Use the existing normalizer for direct callers as well.
    p = xor_problem({"id": "schema-signature", "axioms": list(equations),
                     "conclusion": {"variables": [], "rhs": 0}})
    rows = tuple(_key(e)[0] for e in p["axioms"])
    return len(rows), _canonical_kernel(_kernel(rows), len(rows))


def _rank(signature):
    arity, kernel = signature
    return arity - (len(kernel) + 1).bit_length() + 1


def _schema_id(signature):
    # Signature is a bounded tuple of integers; repr is stable for these types.
    return _h("xor-linear-schema/v1:" + repr(signature))


def _catalog(knowledge, template_ids=None, exclude=None):
    if template_ids is None:
        ids = [r[0] for r in knowledge.memory.db.execute(
            "SELECT id FROM lemma WHERE status='verified' AND family=? AND id<>? "
            "ORDER BY id LIMIT ?", (XOR, exclude or "", MAX_TEMPLATES + 1))]
        truncated = len(ids) > MAX_TEMPLATES
        ids = ids[:MAX_TEMPLATES]
    else:
        ids = list(islice(template_ids, MAX_TEMPLATES + 1))
        if len(ids) > MAX_TEMPLATES or any(type(i) is not str for i in ids):
            raise ValueError("template selection")
        truncated = False
    classes, unavailable, unsupported = {}, [], []
    for lid in sorted(set(ids) - {exclude}):
        item = _support(knowledge, lid)
        if item is None:
            unavailable.append(lid)
            continue
        head, body = item
        if not 2 <= len(body) <= MAX_ARITY:
            unsupported.append(lid)
            continue
        # Check the symbolic coefficient/RHS sum independently of extraction.
        variables, rhs = set(), 0
        for e in body:
            variables.symmetric_difference_update(e["variables"])
            rhs ^= e["rhs"]
        if (tuple(sorted(variables)), rhs) != _key(head):
            raise RuntimeError("source support does not sum to conclusion")
        signature = linear_signature(body)
        classes.setdefault(signature, []).append(lid)
    return classes, unavailable, unsupported, truncated


def discover_schemas(knowledge, *, template_ids=None):
    """Read-only hierarchy: arity/rank -> linear class -> verified source IDs."""
    classes, unavailable, unsupported, truncated = _catalog(knowledge, template_ids)
    groups = {}
    for signature, ids in sorted(classes.items()):
        arity, kernel = signature
        rank = _rank(signature)
        item = {"schema_id": _schema_id(signature), "arity": arity, "rank": rank,
                "dependency_kernel": list(kernel), "source_ids": ids,
                "rhs_policy": "conclusion is XOR of all premise RHS bits"}
        groups.setdefault((arity, rank), []).append(item)
    count = sum(len(ids) for ids in classes.values())
    return {"hierarchy": [{"arity": a, "rank": r, "classes": items}
                          for (a, r), items in sorted(groups.items())],
            "source_count": count, "class_count": len(classes),
            "representative_reduction": count - len(classes),
            "unavailable_ids": unavailable, "unsupported_arity_ids": unsupported,
            "candidate_truncated": truncated,
            "scope": "coefficient-span isomorphism; no logical equivalence or storage deletion"}


def prove_schema(knowledge, raw, *, template_ids=None, max_subset_checks=MAX_SUBSETS,
                 max_rounds=MAX_ROUNDS, max_facts=MAX_FACTS, persist=False):
    """Instantiate and compose replay-derived schemas on actual target facts.

    Each accepted intermediate is separately checked against original axioms.
    No cold search here; budget or matching failure is not a countermodel.
    """
    for v, cap in ((max_subset_checks, MAX_SUBSETS), (max_rounds, MAX_ROUNDS),
                   (max_facts, MAX_FACTS)):
        _bound(v, cap)
    if type(persist) is not bool:
        raise ValueError("persistence flag")
    target = xor_problem(raw)
    target_id = _h(encode(XOR, target))
    classes, unavailable, unsupported, truncated = _catalog(knowledge, template_ids, target_id)
    arities = sorted({sig[0] for sig in classes})
    goal = _key(target["conclusion"])
    known = {}
    for i, axiom in enumerate(target["axioms"]):
        known.setdefault(_key(axiom), ({i}, set(), set()))
    trace, visited = [], set()
    checks = matches = 0

    def metrics():
        return {"subset_checks": checks, "schema_matches": matches,
                "explored_steps": len(trace), "class_count": len(classes),
                "candidate_truncated": truncated, "unavailable_source_ids": unavailable,
                "unsupported_arity_ids": unsupported}

    def failed(reason):
        return {"mode": "unavailable", "reason": reason, "search_calls": 0, **metrics()}

    if goal in known:
        return failed("goal_is_input_axiom")
    if not arities:
        return failed("no_schemas")
    if len(known) >= max_facts:
        return failed("fact_budget")
    for depth in range(1, max_rounds + 1):
        # Layered closure: newly generated facts are usable next round only.
        snapshot = sorted(known)
        added = False
        for arity in arities:
            for body in combinations(snapshot, arity):
                if body in visited:
                    continue
                if checks >= max_subset_checks:
                    return failed("subset_budget")
                visited.add(body)
                checks += 1
                variables, rhs = set(), 0
                for names, bit in body:
                    variables.symmetric_difference_update(names)
                    rhs ^= bit
                head = (tuple(sorted(variables)), rhs)
                if head in known or (not head[0] and head != goal):
                    continue
                signature = linear_signature([_eq(k) for k in body])
                sources = classes.get(signature)
                if sources is None:
                    continue
                matches += 1
                lid = sources[0]  # deterministic representative, already replayed
                parity, deps, ancestry = set(), {lid}, set()
                for k in body:
                    rows, source_ids, nodes = known[k]
                    parity.symmetric_difference_update(rows)
                    deps.update(source_ids)
                    ancestry.update(nodes)
                p = {"id": raw["id"] if head == goal else "schema-intermediate",
                     "axioms": target["axioms"], "conclusion": _eq(head)}
                result = _finish(knowledge, p, xor_problem(p), sorted(parity),
                                 sorted(deps), persist=persist and head == goal,
                                 mode="schema-plan")
                if result is None:
                    return failed("target_consistency_or_replay")
                ancestry.add(len(trace))
                trace.append({"schema_id": _schema_id(signature), "source_id": lid,
                              "premises": [_eq(k) for k in body], "conclusion": _eq(head),
                              "original_rows": sorted(parity), "depth": depth,
                              "certificate": {"indices": result["certificate_indices"],
                                              "axiom_model": result["axiom_model"]}})
                known[head] = (parity, deps, ancestry)
                added = True
                if head == goal:
                    return {**result, **metrics(), "plan_depth": depth,
                            "plan": [trace[i] for i in sorted(ancestry)]}
                if len(known) >= max_facts:
                    return failed("fact_budget")
        if not added:
            return failed("no_schema_plan")
    return failed("round_budget")


class SchemaOptimizer:
    """Opt-in schema route with exact cache priority and existing fallback."""
    def __init__(self, knowledge, *, persistent_feedback=False, metacognition=False):
        self.knowledge = knowledge
        if metacognition:
            from remetheon.memory.research_metacognition import MetacognitiveOptimizer
            self.fallback = MetacognitiveOptimizer(knowledge, persistent_feedback=persistent_feedback)
        else:
            from remetheon.memory.recursive_optimization import RecursiveOptimizer
            self.fallback = RecursiveOptimizer(knowledge, persistent_feedback=persistent_feedback)

    def prove(self, raw, *, persist=False):
        p = xor_problem(raw)
        if self.knowledge.lookup(_h(encode(XOR, p))) is not None:
            return self.fallback.prove(raw, persist=persist)
        result = prove_schema(self.knowledge, raw, persist=persist)
        if result.get("status") == PROVED:
            return {**result, "route_attempts": []}
        return {**self.fallback.prove(raw, persist=persist), "schema_attempt": result}
