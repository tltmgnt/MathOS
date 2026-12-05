"""Deterministic synthetic frontier experiment with independently checked evidence."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.research_frontier import explore_frontier
from remetheon.memory.xor_transfer import PROVED


def run():
    training = [problem("source", [eq("ab", 0), eq("b", 0)], eq("a", 0))]
    seeds = [
        problem("recursive", [eq("x", 1), eq("y", 0), eq("z", 1)], eq("xyz", 0)),
        problem("gap", [eq("ab", 0), eq("c", 0)], eq("a", 0)),
        problem("conflict", [eq("q", 0), eq("q", 1)], eq("q", 0)),
    ]
    k = Knowledge(":memory:")
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"]:
                raise RuntimeError("training admission failed")
        frozen = k.memory.export()
        report = explore_frontier(k, seeds, max_evaluations=8)
        shallow = explore_frontier(k, seeds, max_evaluations=8, max_depth=1)
        for arm in (report, shallow):
            for row in arm["records"]:
                p, result = row["problem"], row["result"]
                if result["status"] != oracle(p) or not _check_result(p, result):
                    raise RuntimeError("oracle or evidence disagreement")
                if (row["certificate"] is not None) != (result["status"] == PROVED):
                    raise RuntimeError("candidate evidence mismatch")
            for seed in arm["seeds"]:
                if seed["status"] == "inconsistent":
                    if oracle(seed["problem"]) != "INCONSISTENT_AXIOMS" or not _check_result(seed["problem"], seed["evidence"]):
                        raise RuntimeError("seed contradiction mismatch")
        if report["summary"]["recursive_pairwise"] < 1 or shallow["summary"]["recursive_pairwise"] != 0:
            raise RuntimeError("recursive expansion control failed")
        if report["summary"]["countermodels"] < 2:
            raise RuntimeError("countermodel refinement control failed")
        if k.memory.export() != frozen:
            raise RuntimeError("evaluation mutated verified memory")
        return {"schema_version": 1, "training": training, "training_memory": frozen,
                "corpus_sha256": sha256(json.dumps([training, seeds], sort_keys=True).encode()).hexdigest(),
                "recursive": report, "shallow": shallow,
                "all_results_oracle_checked": True,
                "scope": "designed synthetic seeds; arms may select different objectives",
                "metric_limits": "candidate evaluations and pair checks omit retrieval, replay and solver costs; no runtime claim"}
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
