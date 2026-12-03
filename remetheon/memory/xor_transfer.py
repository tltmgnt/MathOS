"""Bounded, explicit proof-support transfer between distinct GF(2) problems."""
import json
from itertools import islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheonx import autonomy

MAX_TEMPLATES = 32
PROVED = "PROVED_FINITE_XOR_ENTAILMENT"


def _key(eq):
    return tuple(eq["variables"]), eq["rhs"]


def prove_with_transfer(knowledge, raw, template_ids, *, persist=False):
    """Try named verified supports before cold search.

    No variable renaming or untrusted premise import. Every transported proof
    is checked against target axioms and a target consistency witness.
    With persist=False evaluation does not mutate memory.
    """
    target = xor_problem(raw)
    statement = encode(XOR, target)
    ids = list(islice(template_ids, MAX_TEMPLATES + 1))
    if len(ids) > MAX_TEMPLATES:
        raise ValueError("template limit")
    index = {}
    for i, equation in enumerate(target["axioms"]):
        index.setdefault(_key(equation), []).append(i)
    rows, names = autonomy._rows(target)
    attempts = checks = 0
    model = None
    model_searched = False
    for lid in dict.fromkeys(ids):
        if lid == _h(statement):
            continue  # deliberately measure transfer, not exact cache hits
        attempts += 1
        item = knowledge.lookup(lid)
        if item is None or item["checker"] != XOR:
            continue
        source = json.loads(item["statement"])["claim"]
        if source["conclusion"] != target["conclusion"]:
            continue
        selected = []
        used = {}
        for i in item["certificate"]["indices"]:
            if i == len(source["axioms"]):
                continue
            key = _key(source["axioms"][i])
            occurrence = used.get(key, 0)
            if occurrence >= len(index.get(key, ())):
                break
            selected.append(index[key][occurrence])
            used[key] = occurrence + 1
        else:
            if not model_searched:
                model_searched = True
                for assignment in range(1 << len(names)):
                    checks += 1
                    if all(autonomy._holds(row, assignment) for row in rows):
                        model = assignment
                        break
            if model is None:
                break  # inconsistent target: defer to cold contradiction proof
            cert = {"indices": sorted(selected) + [len(rows)], "axiom_model": model}
            if not knowledge.registry.verify(statement, cert):
                continue
            result = {"id": raw["id"], "status": PROVED, "proof_checked": True,
                      "novelty_established": False, "certificate_indices": cert["indices"],
                      "axiom_model": model, "transfer_hit": True, "source_id": lid,
                      "search_calls": 0, "template_attempts": attempts,
                      "consistency_assignments": checks, "lemma_id": None}
            if persist:
                try:
                    result["lemma_id"] = knowledge.admit(statement, cert, dependencies=(lid,))
                except ValueError:
                    result["storage_unavailable"] = True
            return result
    result = knowledge.prove_xor(raw, reuse=False)
    return {**result, "transfer_hit": False, "source_id": None,
            "template_attempts": attempts, "consistency_assignments": checks}
