"""Designed cross-domain translation controls with assignment-level comparison."""
import argparse
import json
from hashlib import sha256
from itertools import product
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle
from remetheon.memory.mathematical_ir import bridge_xor_cnf, verify_translation
from remetheon.memory.xor_transfer import PROVED


def corpus():
    chain = [eq("ab", 0), eq("bc", 1), eq("cd", 0), eq("de", 1), eq("ef", 1)]
    return [
        problem("entailment", chain, eq("af", 1)),
        problem("opposite", chain, eq("af", 0)),
        problem("missing", chain[:-1], eq("af", 1)),
        problem("inconsistent", chain + [eq("ab", 1)], eq("af", 1)),
        problem("constant", [eq("", 0)], eq("", 0)),
        problem("false-constant", [eq("", 0)], eq("", 1)),
        problem("wide", [eq("abcdef", 1), eq("bcdef", 0)], eq("a", 1)),
    ]


def compare_assignments(p, bridge):
    target = json.loads(bridge["target_statement"])["claim"]
    names = sorted({v for e in p["axioms"] + [p["conclusion"]] for v in e["variables"]})
    count = 0
    for bits in product((0, 1), repeat=len(names)):
        model = dict(zip(names, bits))
        def holds(e):
            return sum(model[v] for v in e["variables"]) % 2 == e["rhs"]
        source = all(holds(a) for a in p["axioms"]) and not holds(p["conclusion"])
        cnf = all(any(bits[abs(x) - 1] == int(x > 0) for x in c) for c in target["cnf"])
        if source != cnf:
            raise RuntimeError("assignment-level translation disagreement")
        count += 1
    return count


def run():
    cases = corpus()
    k = Knowledge(":memory:")
    try:
        frozen = k.memory.export()
        rows = []
        for p in cases:
            b = bridge_xor_cnf(k, p)
            if b["source_status"] != oracle(p) or not verify_translation(k.registry, b):
                raise RuntimeError("source classification or bridge replay disagreement")
            count = compare_assignments(p, b)
            target = json.loads(b["target_statement"])["claim"]
            rows.append({"problem": p, "bridge": b, "assignments_checked": count,
                         "clauses": len(target["cnf"]),
                         "rup_additions": len(b["target_certificate"].get("proof", []))})
        if k.memory.export() != frozen:
            raise RuntimeError("read-only translation mutated memory")
        return {"schema_version": 1, "cases": rows,
                "corpus_sha256": sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest(),
                "summary": {"cases": len(rows),
                            "assignments_checked": sum(r["assignments_checked"] for r in rows),
                            "entailments": sum(r["bridge"]["source_status"] == PROVED for r in rows),
                            "countermodels": sum(r["bridge"]["source_status"] == "COUNTERMODEL_FOUND" for r in rows),
                            "inconsistent": sum(r["bridge"]["source_status"] == "INCONSISTENT_AXIOMS" for r in rows),
                            "rup_additions": sum(r["rup_additions"] for r in rows)},
                "all_results_oracle_checked": True,
                "scope": "designed finite XOR-to-CNF translation controls; not cross-domain research generalization",
                "metric_limits": "enumerated assignments and proof additions are not runtime or total work"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
