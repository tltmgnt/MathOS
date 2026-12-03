"""Deterministic synthetic GF(2) transfer benchmark with frozen memory.

The split is held out from memory, not an independently held-out research
corpus. Designed transfer-positive and negative controls are reported separately.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.xor_transfer import prove_with_transfer, PROVED
from remetheonx import autonomy


def _eq(names, rhs):
    return {"variables": list(names), "rhs": rhs}


def _problem(identifier, axioms, conclusion):
    return {"id": identifier, "axioms": axioms, "conclusion": conclusion}


def corpus(seed=1729):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    rng = random.Random(seed)
    train, test = [], []
    for i in range(6):
        a, b, c, d, e = (f"v{i}{x}" for x in "abcde")
        x, y, z = (rng.randrange(2) for _ in range(3))
        support = [_eq([a, b], x), _eq([b, c], y)]
        conclusion = _eq([a, c], x ^ y)
        train.append(_problem(f"train-{i}", support, conclusion))
        augmented = support + [_eq([b, d], z), _eq([b, e], z ^ 1)]
        rng.shuffle(augmented)
        test.extend([
            ("augmented-tree", _problem(f"tree-{i}", augmented, conclusion)),
            ("opposite-conclusion", _problem(f"opposite-{i}", augmented, _eq([a, c], x ^ y ^ 1))),
            ("missing-premise", _problem(f"missing-{i}", [support[0], _eq([b, d], z)], conclusion)),
            ("inconsistent", _problem(f"conflict-{i}", augmented + [_eq([a, b], x ^ 1)], conclusion)),
            ("unseen-disjoint", _problem(f"disjoint-{i}", [_eq([f"u{i}a", f"u{i}b"], x),
               _eq([f"u{i}b", f"u{i}c"], y)], _eq([f"u{i}a", f"u{i}c"], x ^ y))),
        ])
    return train, test


def _signature(raw):
    p = xor_problem(raw)
    p["axioms"] = sorted(p["axioms"], key=lambda eq: (eq["variables"], eq["rhs"]))
    return encode(XOR, p)


def oracle(raw):
    """Independent dictionary-based exhaustive truth-table classification."""
    p = autonomy.validate_problem(raw)
    names = sorted({v for eq in p["axioms"] + [p["conclusion"]] for v in eq["variables"]})
    consistent = False
    for bits in product((0, 1), repeat=len(names)):
        values = dict(zip(names, bits))
        def holds(eq):
            return sum(values[v] for v in eq["variables"]) % 2 == eq["rhs"]
        if all(holds(eq) for eq in p["axioms"]):
            consistent = True
            if not holds(p["conclusion"]):
                return "COUNTERMODEL_FOUND"
    return PROVED if consistent else "INCONSISTENT_AXIOMS"


def _check_result(raw, result):
    """Replay emitted proof or model, not just the reported status."""
    p = xor_problem(raw)
    rows, names = autonomy._rows(p)
    status = result["status"]
    if status == PROVED:
        expanded, _ = autonomy._rows(p, negate=True)
        return autonomy.check_certificate(expanded, result["certificate_indices"],
                                          required_index=len(rows))
    if status == "INCONSISTENT_AXIOMS":
        return autonomy.check_certificate(rows, result["certificate_indices"])
    if status == "COUNTERMODEL_FOUND":
        model = result["countermodel"]
        if set(model) != set(names) or any(type(v) is not int or v not in (0, 1) for v in model.values()):
            return False
        def holds(eq):
            return sum(model[v] for v in eq["variables"]) % 2 == eq["rhs"]
        return all(holds(eq) for eq in p["axioms"]) and not holds(p["conclusion"])
    return False


def run(seed=1729):
    train, test = corpus(seed)
    train_signatures = {_signature(p) for p in train}
    test_signatures = {_signature(p) for _, p in test}
    if train_signatures & test_signatures or len(test_signatures) != len(test):
        raise RuntimeError("split leakage or duplicate test")
    rows = []
    with TemporaryDirectory(prefix="mathos-transfer-") as directory:
        k = Knowledge(str(Path(directory) / "memory.db"))
        try:
            ids = []
            for p in train:
                result = k.prove_xor(p)
                if result["status"] != PROVED or not result["lemma_id"] or oracle(p) != PROVED:
                    raise RuntimeError("training proof failed")
                ids.append(result["lemma_id"])
            before = k.memory.export()
            for family, p in test:
                cold = k.prove_xor(p, reuse=False)
                warm = prove_with_transfer(k, p, ids)
                expected = oracle(p)
                if any(r["status"] != expected or not _check_result(p, r) for r in (cold, warm)):
                    raise RuntimeError("benchmark evidence mismatch: " + p["id"])
                rows.append({"family": family, "problem": p, "expected": expected,
                             "baseline": cold, "transfer": warm})
            if k.memory.export() != before:
                raise RuntimeError("evaluation mutated training memory")
        finally:
            k.close()
    def summarize(group):
        return {"cases": len(group),
                "proved": sum(r["expected"] == PROVED for r in group),
                "baseline_search_calls": sum(r["baseline"]["search_calls"] for r in group),
                "transfer_search_calls": sum(r["transfer"]["search_calls"] for r in group),
                "transfer_hits": sum(r["transfer"]["transfer_hit"] for r in group),
                "template_attempts": sum(r["transfer"]["template_attempts"] for r in group),
                "consistency_assignments": sum(r["transfer"]["consistency_assignments"] for r in group)}
    digest = sha256(json.dumps({"train": train, "test": test}, sort_keys=True).encode()).hexdigest()
    return {"schema_version": 1, "seed": seed, "corpus_sha256": digest,
            "scope": "synthetic finite GF(2); test statements held out from frozen memory",
            "training_cases": len(train), "training": train, "training_memory": before,
            "summary": summarize(rows),
            "families": {f: summarize([r for r in rows if r["family"] == f])
                         for f in sorted({r["family"] for r in rows})},
            "results": rows, "all_results_oracle_checked": True,
            "metric_limits": "search calls exclude replay, consistency scan, lookup and training; no speedup claim"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(args.seed), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
