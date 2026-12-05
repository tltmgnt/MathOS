"""Bounded GF(2) proof abstraction, injective renaming and exact composition.

Only checked source certificates enter the matcher. All derived certificates
are checked against the actual target, including a consistency witness.
"""
import json
from itertools import permutations, islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_transfer import PROVED, MAX_TEMPLATES
from remetheonx import autonomy

MAX_MAPPINGS = 100_000


def _key(eq):
    return tuple(eq["variables"]), eq["rhs"]


def _support(knowledge, lid):
    record = knowledge.lookup(lid)
    if record is None or record["checker"] != XOR:
        return None
    claim = json.loads(record["statement"])["claim"]
    return (claim["conclusion"],
            [claim["axioms"][i] for i in record["certificate"]["indices"]
             if i < len(claim["axioms"])])


def _rename(eq, mapping):
    return tuple(sorted(mapping[v] for v in eq["variables"])), eq["rhs"]


def _indices(keys, target):
    available = {}
    for i, eq in enumerate(target["axioms"]):
        available.setdefault(_key(eq), []).append(i)
    counts, selected = {}, []
    for key in keys:
        count = counts.get(key, 0)
        if count >= len(available.get(key, ())):
            return None
        selected.append(available[key][count])
        counts[key] = count + 1
    return selected


def abstract_support(knowledge, lid, *, max_mappings=MAX_MAPPINGS):
    """Canonical support pattern up to injective variable renaming, or None.

    The result is a search hint, not a separately certified mathematical claim.
    Multiplicity, right-hand sides and conclusion are preserved.
    """
    _validate_budget(max_mappings)
    item = _support(knowledge, lid)
    if item is None:
        return None
    conclusion, premises = item
    names = sorted({v for eq in premises + [conclusion] for v in eq["variables"]})
    best = None
    for i, labels in enumerate(permutations(range(len(names)))):
        if i >= max_mappings:
            return None  # never call a partial minimum canonical
        mapping = dict(zip(names, labels))
        candidate = (_rename(conclusion, mapping),
                     tuple(sorted(_rename(eq, mapping) for eq in premises)))
        if best is None or candidate < best:
            best = candidate
    return best


def _validate_budget(max_mappings):
    if type(max_mappings) is not int or not 1 <= max_mappings <= MAX_MAPPINGS:
        raise ValueError("mapping budget")


def _finish(knowledge, raw, target, selected, source_ids, *, persist, mode, mapping=None):
    rows, names = autonomy._rows(target)
    model = next((a for a in range(1 << len(names))
                  if all(autonomy._holds(row, a) for row in rows)), None)
    if model is None:
        return None
    # In composition the same target row may occur twice; GF(2) cancels it.
    parity = set()
    for i in selected:
        parity.symmetric_difference_update((i,))
    cert = {"indices": sorted(parity) + [len(rows)], "axiom_model": model}
    statement = encode(XOR, target)
    if not knowledge.registry.verify(statement, cert):
        return None
    result = {"id": raw["id"], "status": PROVED, "proof_checked": True,
              "novelty_established": False, "certificate_indices": cert["indices"],
              "axiom_model": model, "mode": mode, "source_ids": list(source_ids),
              "mapping": mapping, "search_calls": 0, "lemma_id": None}
    if persist:
        try:
            result["lemma_id"] = knowledge.admit(statement, cert, dependencies=tuple(source_ids))
        except ValueError:
            result["storage_unavailable"] = True
    return result


def _cold(knowledge, raw, attempts, exhausted=False):
    return {**knowledge.prove_xor(raw, reuse=False), "mode": "cold",
            "source_ids": [], "mapping": None, "mapping_attempts": attempts,
            "mapping_budget_exhausted": exhausted}


def prove_renamed(knowledge, raw, template_ids, *, max_mappings=MAX_MAPPINGS, persist=False):
    """Try bounded injective matches, preserving RHS and selected premise rows."""
    _validate_budget(max_mappings)
    target = xor_problem(raw)
    ids = list(islice(template_ids, MAX_TEMPLATES + 1))
    if len(ids) > MAX_TEMPLATES:
        raise ValueError("template limit")
    target_names = sorted({v for eq in target["axioms"] + [target["conclusion"]]
                           for v in eq["variables"]})
    target_conclusion = _key(target["conclusion"])
    attempts = 0
    for lid in dict.fromkeys(ids):
        if lid == _h(encode(XOR, target)):
            continue
        item = _support(knowledge, lid)
        if item is None:
            continue
        conclusion, premises = item
        if conclusion["rhs"] != target_conclusion[1]:
            continue
        source_conclusion = conclusion["variables"]
        if len(source_conclusion) != len(target_conclusion[0]):
            continue
        other = sorted({v for eq in premises for v in eq["variables"]} - set(source_conclusion))
        remaining = sorted(set(target_names) - set(target_conclusion[0]))
        if len(other) > len(remaining):
            continue
        for head in permutations(target_conclusion[0]):
            for tail in permutations(remaining, len(other)):
                if attempts >= max_mappings:
                    return _cold(knowledge, raw, attempts, True)
                attempts += 1
                mapping = dict(zip(source_conclusion + other, head + tail))
                selected = _indices([_rename(eq, mapping) for eq in premises], target)
                if selected is None:
                    continue
                result = _finish(knowledge, raw, target, selected, [lid], persist=persist,
                                 mode="renamed", mapping=mapping)
                if result is not None:
                    return {**result, "mapping_attempts": attempts,
                            "mapping_budget_exhausted": False}
                # Matched support implies entailment, so failure means consistency
                # or replay was unavailable; further mappings cannot justify reuse.
                return _cold(knowledge, raw, attempts)
    return _cold(knowledge, raw, attempts)


def prove_composed(knowledge, raw, first_id, second_id, *, persist=False):
    """Substitute one checked intermediate lemma into another checked support.

    Exact variable names only; the intermediate must occur exactly once in
    the second selected support and be absent from the actual target axioms.
    """
    target = xor_problem(raw)
    target_id = _h(encode(XOR, target))
    if first_id == second_id or target_id in (first_id, second_id):
        return _cold(knowledge, raw, 0)
    first, second = _support(knowledge, first_id), _support(knowledge, second_id)
    if first is None or second is None:
        return _cold(knowledge, raw, 0)
    intermediate, support_a = first
    conclusion, support_b = second
    middle = _key(intermediate)
    keys_b = [_key(eq) for eq in support_b]
    if (conclusion != target["conclusion"] or keys_b.count(middle) != 1
            or middle in {_key(eq) for eq in target["axioms"]}):
        return _cold(knowledge, raw, 0)
    keys_b.remove(middle)
    a = _indices([_key(eq) for eq in support_a], target)
    b = _indices(keys_b, target)
    if a is None or b is None:
        return _cold(knowledge, raw, 0)
    result = _finish(knowledge, raw, target, a + b, [first_id, second_id],
                     persist=persist, mode="composed")
    return {**result, "mapping_attempts": 0, "mapping_budget_exhausted": False} if result else _cold(knowledge, raw, 0)
