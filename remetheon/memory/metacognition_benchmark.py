"""Paired, frozen-policy synthetic evaluation with orbit-disjoint partitions."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.recursive_optimization import RecursiveOptimizer
from remetheon.memory.research_frontier import _verify_result
from remetheon.memory.research_metacognition import (
    MetacognitiveOptimizer, audit_split, summarize_attempts,
)
from remetheon.memory.xor_transfer import PROVED


class FrozenBaseline(RecursiveOptimizer):
    learn = True

    def _observe(self, context, route, result):
        if self.learn:
            super()._observe(context, route, result)


def corpus():
    def p(name, rows, goal):
        def decode(s):
            return eq(s[:-1], int(s[-1]))
        return problem(name, [decode(r) for r in rows], decode(goal))
    return (
        [p("train-one", ["ab0", "bc0"], "ac0"),
         p("train-two", ["abc1", "c0"], "ab1")],
        [p("cal-exact", ["ab0", "bc0", "c0"], "ac0"),
         p("cal-renamed", ["xy0", "yz0", "z1"], "xz0"),
         p("cal-gap", ["a1", "bc0", "c0"], "ab1"),
         p("cal-negative", ["a0", "b0", "c0"], "ab1")],
        [p("test-exact", ["ab0", "bc0", "b1"], "ac0"),
         p("test-renamed", ["xy0", "yz0", "y0"], "xz0"),
         p("test-gap", ["a0", "bc1", "c0"], "ab1"),
         p("test-negative", ["a1", "b1", "c0"], "ab1"),
         p("test-conflict", ["a0", "a1", "b0"], "ab1")],
    )


def run(*, timing=False):
    training, calibration, evaluation = corpus()
    split = audit_split(training, calibration, evaluation)
    k = Knowledge(":memory:")
    try:
        for p in training:
            if not k.prove_xor(p)["lemma_id"] or oracle(p) != PROVED:
                raise RuntimeError("training admission failed")
        frozen = k.memory.export()
        engines = {"baseline": FrozenBaseline(k), "cost_aware": MetacognitiveOptimizer(k)}

        def evaluate(batch):
            rows = []
            for p in batch:
                expected = oracle(p)
                row = {"problem": p, "expected": expected}
                for name, engine in engines.items():
                    start = perf_counter_ns() if timing else 0
                    result = engine.prove(p, persist=False)
                    if timing:
                        row.setdefault("elapsed_ns", {})[name] = perf_counter_ns() - start
                    if result["status"] != expected or not _check_result(p, result):
                        raise RuntimeError("oracle or proof/model mismatch: " + p["id"])
                    if expected == PROVED:
                        _verify_result(k, p, result)
                    row[name] = result
                rows.append(row)
            return rows

        calibrated = evaluate(calibration)
        contexts = sorted({engines["baseline"].context(p) for p in calibration + evaluation})
        def snapshot():
            return {"baseline": {c: engines["baseline"].history(c) for c in contexts},
                    "cost_aware": {c: engines["cost_aware"].cost_history(c) for c in contexts}}
        before = snapshot()
        for engine in engines.values():
            engine.learn = False
        tested = evaluate(evaluation)
        if before != snapshot() or k.memory.export() != frozen:
            raise RuntimeError("evaluation changed frozen policy or verified memory")
        return {"schema_version": 1, "training": training, "training_memory": frozen,
                "split_counts": split, "orbit_disjoint": True, "frozen_feedback": before,
                "corpus_sha256": sha256(json.dumps([training, calibration, evaluation],
                                                  sort_keys=True).encode()).hexdigest(),
                "calibration": calibrated, "evaluation": tested,
                "summary": {name: summarize_attempts(r[name] for r in tested) for name in engines},
                "all_results_oracle_checked": True, "timing_enabled": timing,
                "scope": "small designed synthetic orbit-disjoint partitions, not an independent external holdout",
                "metric_limits": "route work excludes retrieval, replay and cold costs; optional timings are single-run observations"}
    finally:
        k.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    output = json.dumps(run(timing=args.timing), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
