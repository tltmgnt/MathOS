"""Matched finite optimization on authored instances of pinned Lean sources.

Setup and exact oracle are outside the arm meters. Each arm gets identical
replayed supports, scenario weights, capacity and shared metered allowances.
No generalization or wall-clock speedup claim. Sequential process only.
"""
import argparse
import itertools
import json
import subprocess
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from mathos.memory.case_research import proof_portfolio
from mathos.memory.contextual_composition import prove_with_records
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.portfolio_branch_pruning import kernel_branch_search
from mathos.memory.portfolio_compaction import kernel_compact_partition
from mathos.memory.portfolio_kernel_model import compile_model, make_certificate
from mathos.memory.portfolio_partition import partition_report
from mathos.memory.portfolio_selection import select_portfolio
from mathos.memory.portfolio_topk import make_topk_certificate, kernel_check_topk
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory, _digest
from mathos.proof_analysis.tga_engine import Budget, ResourceLimitError
from scripts.contextual_strategy_benchmark import TRUE
from scripts.contextual_strategy_source_evaluation import UPSTREAM, provenance, source_fixture

CASES = ("and_imp_left", "or_comm_forward")
ARMS = ("subset", "branch", "compact_partition")


def compare(model, k, *, lean_executable, lean_path, work_cap=500000,
            check_cap=64, timeout=30):
    if any(type(v) is not int or v < 1 for v in (work_cap, check_cap)):
        raise ValueError("positive arm limits required")
    opts = dict(lean_executable=lean_executable, lean_path=lean_path, timeout=timeout)
    original_tick, original_run = Budget.tick, subprocess.run
    results = []
    for arm in ARMS:
        work, checks, source_bytes, nodes = 0, 0, 0, 0

        def tick(budget, amount=1):
            nonlocal work
            if work + amount > work_cap:
                raise ResourceLimitError("shared arm work cap")
            work += amount
            return original_tick(budget, amount)

        def run(args, *a, **kw):
            nonlocal checks, source_bytes
            if checks >= check_cap:
                raise ResourceLimitError("shared arm kernel invocation cap")
            checks += 1
            source_bytes += Path(args[-1]).stat().st_size
            return original_run(args, *a, **kw)

        start = perf_counter()
        report, status = None, "complete"
        with patch.object(Budget, "tick", tick), patch.object(subprocess, "run", run):
            try:
                if arm == "subset":
                    best = make_topk_certificate(model, k, [])
                    upper = best
                    budget = Budget(__import__("mathos.proof_analysis.tga_engine",
                                      fromlist=["Limits"]).Limits())
                    for size in range(min(k, len(model["routes"])) + 1):
                        for c in itertools.combinations(model["routes"], size):
                            budget.tick(1 + size)
                            nodes += 1
                            cert = make_topk_certificate(model, k, list(c))
                            if cert["lower"] > best["lower"]:
                                best = cert
                            if cert["upper"] < upper["upper"]:
                                upper = cert
                    if not kernel_check_topk(model, k, best, **opts):
                        raise ValueError("lower witness rejected")
                    if not kernel_check_topk(model, k, upper, **opts):
                        raise ValueError("upper witness rejected")
                    report = {"lower": best["lower"], "upper": upper["upper"],
                              "selected": best["selected"]}
                elif arm == "branch":
                    report = kernel_branch_search(model, k, max_nodes=64, **opts)
                    nodes = report["expanded"]
                else:
                    splits, selected = [], []
                    for _ in range(65):
                        current = partition_report(model, k, splits, selected)
                        selected = current["selected"]
                        nodes = 2 * len(splits) + 1
                        if current["lower"] == current["upper"] or len(splits) == 64:
                            break
                        eligible = [(-c["upper"], p) for p, c in current["leaves"].items()
                                    if c["upper"] > current["lower"] and c["remaining"]
                                    and len(c["fixed"]) < k and len(p) < 64]
                        if not eligible:
                            break
                        splits.append(min(eligible)[1])
                    compact = kernel_compact_partition(model, k, splits, selected, **opts)
                    report = {"lower": compact["after"]["lower"],
                              "upper": compact["after"]["upper"],
                              "selected": compact["selected"],
                              "certificate_nodes_before": compact["nodes_before"],
                              "certificate_nodes_after": compact["nodes_after"]}
            except (ResourceLimitError, subprocess.TimeoutExpired):
                status, report = "deferred", None
        results.append({"arm": arm, "status": status, "report": report,
                        "search_nodes": nodes, "kernel_calls": checks,
                        "kernel_source_bytes": source_bytes, "charged_work": work,
                        "elapsed_seconds": perf_counter() - start})
    return results


def measure(name, *, lean_executable, lean_path, work_cap=500000,
            check_cap=64, timeout=30):
    mem = TheoremMemory(":memory:", lean=lean_executable, timeout=timeout)
    try:
        ctx, _ = source_fixture(mem, name)
        first = prove_with_records(ctx, [], case_analysis=True)
        bridge_ctx = ContextualDiscovery(mem, [TRUE] + ctx._hypotheses,
                                         ctx._conclusion, profile=ctx.profile)
        bridge = prove_with_records(bridge_ctx, [], case_analysis=True)
        if first["status"] != "kernel_checked" or bridge["status"] != "kernel_checked":
            raise ValueError("source-derived setup did not produce checked proofs")
        seed = mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)})
        other = mem.compose(ctx.conditional_graph, bridge["proof"], [seed])
        portfolio = proof_portfolio(ctx)
        supports = portfolio["supports"]
        if first["proof"] == other or len(supports) < 2:
            raise ValueError("source-derived portfolio lacks distinct checked routes")
        scenarios = {"base": ([], 1)}
        for r in sorted({d for support in supports.values() for d in support}):
            scenarios["withdraw:" + r] = ([r], 1)
        model = compile_model(supports, scenarios)
        manifest = {"case": name, "sources": provenance(name), "goal": ctx.goal_id,
                    "supports": supports, "scenarios": scenarios, "capacity": 2}
        optimum = select_portfolio(supports, scenarios, 2)["score"]
        runs = compare(model, 2, lean_executable=lean_executable, lean_path=lean_path,
                       work_cap=work_cap, check_cap=check_cap, timeout=timeout)
        for r in runs:
            if r["report"] is not None:
                if not r["report"]["lower"] <= optimum <= r["report"]["upper"]:
                    raise ValueError("benchmark interval excludes exact oracle")
                r["gap"] = r["report"]["upper"] - r["report"]["lower"]
        return {"manifest": manifest, "manifest_id": _digest(manifest),
                "exact_oracle": optimum, "runs": runs}
    finally:
        mem.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--lean-path", required=True)
    parser.add_argument("--work-cap", type=int, default=500000)
    parser.add_argument("--check-cap", type=int, default=64)
    args = parser.parse_args()
    results = [measure(name, lean_executable=args.lean, lean_path=args.lean_path,
                       work_cap=args.work_cap, check_cap=args.check_cap) for name in CASES]
    print(json.dumps({"schema": "mathos.source-portfolio-optimization/v1",
                      "upstream": UPSTREAM, "work_cap": args.work_cap,
                      "check_cap": args.check_cap, "cases": results,
                      "generalization_certification": "NOT_CERTIFIED"}, sort_keys=True))


if __name__ == "__main__":
    main()
