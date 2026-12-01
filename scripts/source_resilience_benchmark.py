"""Paired resilience evaluation on authored instances of pinned Lean sources.

Run: python -m scripts.source_resilience_benchmark
Source provenance is inherited from contextual_strategy_source_evaluation.
The extra implication is authored benchmark input, not an upstream proof.
All arms receive identical checked input records. Setup is outside the
per-arm meter; evaluation charges checker calls and instrumented Budget.tick
units, not all CPU work. Sequential Init-profile execution only.
"""
import argparse
from collections import Counter
import json
from unittest.mock import patch

from mathos.memory import general_theorem
from mathos.memory.case_research import (
    expand_proof_portfolio, expand_proof_portfolio_multistep, proof_portfolio,
)
from mathos.memory.contextual_composition import prove_with_records
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory, ReplayFailure, _digest
from mathos.proof_analysis.tga_engine import Budget, ResourceLimitError
from scripts.contextual_strategy_benchmark import Meter, TRUE, eq, fingerprint
from scripts.contextual_strategy_source_evaluation import CASES, UPSTREAM, provenance, source_fixture
from scripts.contextual_strategy_evaluation import binary

ARMS = ("first_proof", "resilience_expansion")
THREE_ARMS = ARMS + ("multistep_expansion",)
ALLOCATION_ARMS = ("sequential_allocation", "adaptive_allocation")
PARETO_ARMS = ALLOCATION_ARMS + ("pareto_allocation",)


def measure(name, *, check_cap=512, work_cap=5_000_000, max_expansions=2, timeout=30,
            missing_antecedent=False, max_discovery_steps=8, allocation_comparison=False,
            checker_weights=(), pareto_comparison=False):
    if (type(missing_antecedent) is not bool or type(allocation_comparison) is not bool
            or type(pareto_comparison) is not bool
            or (pareto_comparison and not allocation_comparison)
            or (allocation_comparison and not missing_antecedent) or any(type(x) is not int or x < 1 for x in
            (check_cap, work_cap, max_expansions, max_discovery_steps))):
        raise ValueError("positive benchmark bounds required")
    if (type(checker_weights) not in (tuple, list) or len(checker_weights) > 8
            or any(type(w) is not int or w < 1 for w in checker_weights)
            or len(set(checker_weights)) != len(checker_weights)
            or (checker_weights and not allocation_comparison)):
        raise ValueError("invalid checker weight grid")
    mem = TheoremMemory(":memory:", timeout=timeout)
    try:
        ctx, records = source_fixture(mem, name)
        # Fixed authored setup: arithmetic requires its two source facts;
        # the logical instances are locally provable. No hidden oracle.
        selected = records[1:] if name == "nat_add_identities" else []
        antecedent = binary("and", TRUE, TRUE) if missing_antecedent else TRUE
        seed = (None if missing_antecedent else
                mem.admit(TRUE, {"kind": "term", "term": primitive(TRUE, ctx.profile)}))
        bridge_ctx = ContextualDiscovery(mem, [antecedent] + ctx._hypotheses,
                                         ctx._conclusion, profile=ctx.profile)
        bridge = prove_with_records(bridge_ctx, selected, case_analysis=True)
        if bridge["status"] != "kernel_checked":
            return {"case": name, "sources": provenance(name), "status": "setup_unusable",
                    "setup_status": bridge["status"], "runs": []}
        if missing_antecedent and list(mem.exact_candidates(antecedent, profile=ctx.profile)):
            raise ValueError("missing antecedent already has a stored proof")
        competing = []
        if allocation_comparison:
            other = binary("and", eq(101), eq(102))
            other_ctx = ContextualDiscovery(mem, [other] + ctx._hypotheses,
                                            ctx._conclusion, profile=ctx.profile)
            alternative = prove_with_records(other_ctx, selected, case_analysis=True)
            if alternative["status"] != "kernel_checked":
                return {"case": name, "sources": provenance(name), "status": "setup_unusable",
                        "setup_status": alternative["status"], "runs": []}
            for graph, rid in ((antecedent, bridge["proof"]), (other, alternative["proof"])):
                if list(mem.exact_candidates(graph, profile=ctx.profile)):
                    raise ValueError("competing antecedent already proved")
                competing.append({"goal": ContextualDiscovery(mem, [], graph,
                                  profile=ctx.profile).goal_id, "bridge": rid})
        initial = fingerprint(mem)
        manifest = {"case": name, "sources": provenance(name), "goal": ctx.goal_id,
                    "baseline": initial, "selected_records": selected,
                    "authored_bridge": bridge["proof"], "antecedent": seed}
        if missing_antecedent:
            manifest.update(antecedent_goal=ContextualDiscovery(mem, [], antecedent,
                            profile=ctx.profile).goal_id, antecedent_mode="missing")
        if allocation_comparison:
            manifest["competing_antecedents"] = competing
        runs = []
        arms = (PARETO_ARMS if pareto_comparison else ALLOCATION_ARMS if allocation_comparison else
                THREE_ARMS if missing_antecedent else ARMS)
        arms = (*arms, *(f"cost_sensitive_{w}" for w in checker_weights))
        for arm in arms:
            weight = int(arm.rsplit("_", 1)[1]) if arm.startswith("cost_sensitive_") else None
            clone = TheoremMemory(":memory:", lean=mem.lean, timeout=mem.timeout)
            try:
                mem.db.backup(clone.db)
                if fingerprint(clone) != initial:
                    raise ValueError("benchmark clone mismatch")
                local = ContextualDiscovery(clone, ctx._hypotheses, ctx._conclusion,
                                            profile=ctx.profile)
                meter = Meter(general_theorem.check, Budget.tick, check_cap, work_cap)
                result = {"status": "deferred"}
                baseline = final = after = None
                events, proof = [], None
                failure = None

                def tick(budget, amount=1):
                    return meter.tick(budget, amount)

                with patch.object(general_theorem, "check", meter.check), patch.object(Budget, "tick", tick):
                    try:
                        result = prove_with_records(local, selected, case_analysis=True)
                        if result["status"] == "kernel_checked":
                            proof = result["proof"]
                            local._checked(proof, local.conditional_graph)
                            baseline = proof_portfolio(local)
                            if arm != "first_proof":
                                for _ in range(max_expansions):
                                    event = (expand_proof_portfolio_multistep(
                                        local, max_discovery_steps=max_discovery_steps,
                                        allocation_policy=("cost_sensitive" if weight is not None else
                                                           "pareto" if arm == "pareto_allocation" else
                                                           "adaptive" if arm == "adaptive_allocation"
                                                           else "sequential"),
                                        checker_weight=weight if weight is not None else 64)
                                        if weight is not None or arm in ("multistep_expansion", *PARETO_ARMS) else
                                        expand_proof_portfolio(local))
                                    events.append(event)
                                    if event["status"] not in ("portfolio_expanded", "antecedent_step_limit"):
                                        break
                            final = proof_portfolio(local)
                            # Same withdrawal intervention in both independent clones.
                            clone.quarantine(proof, "benchmark withdrawal of first proof")
                            after = proof_portfolio(local)
                    except (ValueError, ReplayFailure, ResourceLimitError):
                        failure = "evaluation_unusable_or_deferred"
                def metric(p):
                    if p is None:
                        return None
                    return {"routes": len(p["supports"]),
                            "minimum_withdrawal_count": p["minimum_withdrawal_count"],
                            "common_records": p["common_records"]}
                distribution = Counter(e["antecedent"] for event in events
                                       for e in event.get("antecedent_search", []))
                runs.append({"arm": arm, "checker_weight": weight, "baseline": initial, "goal": local.goal_id,
                             "first_status": result["status"], "first_proof": proof,
                             "before_expansion": metric(baseline),
                             "before_withdrawal": metric(final),
                             "after_withdrawal": metric(after),
                             "survived_withdrawal": (bool(after["supports"]) if after is not None else None),
                             "evaluation_failure": failure, "expansion_events": events,
                             "discovery_distribution": dict(sorted(distribution.items())),
                             "discovery_steps": sum(distribution.values()),
                             "checker_calls": meter.checks, "charged_work_units": meter.work,
                             "denied_checker_calls": meter.denied_checks,
                             "denied_work_charges": meter.denied_work})
            finally:
                clone.close()
            if fingerprint(mem) != initial:
                raise ValueError("benchmark source modified")
        return {**manifest, "status": "evaluated", "manifest_id": _digest(manifest),
                "runs": runs}
    finally:
        mem.close()


def run(*, cases=CASES, check_cap=512, work_cap=5_000_000, max_expansions=2, timeout=30,
        missing_antecedent=False, max_discovery_steps=8, allocation_comparison=False,
            checker_weights=(), pareto_comparison=False):
    if not cases or len(set(cases)) != len(cases) or any(c not in CASES for c in cases):
        raise ValueError("invalid benchmark cases")
    results = [measure(c, check_cap=check_cap, work_cap=work_cap,
                       max_expansions=max_expansions, timeout=timeout,
                       missing_antecedent=missing_antecedent,
                       max_discovery_steps=max_discovery_steps,
                       allocation_comparison=allocation_comparison, checker_weights=checker_weights,
                       pareto_comparison=pareto_comparison) for c in cases]
    return {"schema": ("mathos.source-resilience-benchmark/v4" if checker_weights or pareto_comparison else
                       "mathos.source-resilience-benchmark/v3" if allocation_comparison else
                       "mathos.source-resilience-benchmark/v2" if missing_antecedent else
                       "mathos.source-resilience-benchmark/v1"), "upstream_commit": UPSTREAM,
            "corpus": "authored_closed_instances_with_authored_implication_support",
            "check_cap": check_cap, "work_cap": work_cap, "max_expansions": max_expansions,
            "per_check_timeout": timeout, "cases": results,
            "missing_antecedent": missing_antecedent, "max_discovery_steps": max_discovery_steps,
            "allocation_comparison": allocation_comparison, "checker_weights": list(checker_weights),
            "pareto_comparison": pareto_comparison,
            "generalization_certification": "NOT_CERTIFIED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument("--check-cap", type=int, default=512)
    parser.add_argument("--work-cap", type=int, default=5_000_000)
    parser.add_argument("--max-expansions", type=int, default=2)
    parser.add_argument("--missing-antecedent", action="store_true")
    parser.add_argument("--max-discovery-steps", type=int, default=8)
    parser.add_argument("--allocation-comparison", action="store_true")
    parser.add_argument("--checker-weight", type=int, action="append", default=[])
    parser.add_argument("--pareto-comparison", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(cases=tuple(args.case or CASES), check_cap=args.check_cap,
                         work_cap=args.work_cap, max_expansions=args.max_expansions,
                         missing_antecedent=args.missing_antecedent or args.allocation_comparison or args.pareto_comparison,
                         allocation_comparison=args.allocation_comparison or args.pareto_comparison,
                         pareto_comparison=args.pareto_comparison,
                         checker_weights=args.checker_weight,
                         max_discovery_steps=args.max_discovery_steps),
                     sort_keys=True))


if __name__ == "__main__":
    main()
