"""Paired case acquisition/recovery evaluation, sequential and Init-only.

Run python -m scripts.case_recovery_benchmark. Source-derived arithmetic
instances are authored case scaffolds, not held-out research problems.
Library admission and clone setup are outside measured phase allowances.
Checker calls include replay; Budget.tick charges are not CPU instructions.
"""
import argparse
from collections import Counter
import json
from unittest.mock import patch

from mathos.memory import general_theorem
from mathos.memory.case_research import CaseResearch
from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.theorem_memory import INIT_PROFILE, ReplayFailure, TheoremMemory, _append, _json
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError
from scripts.contextual_strategy_benchmark import FALSE, Meter, fingerprint
from scripts.contextual_strategy_evaluation import binary
from scripts.contextual_strategy_source_evaluation import add_identity, provenance

ARMS = ("all", "delete")
MODES = ("library", "preacquired")
CASES = {"original": (5, 7), "calibration": (11, 13),
         "evaluation_a": (17, 19), "evaluation_b": (23, 29)}


def source_fixture(memory, case="original"):
    # The Nat.add identities are sourced; the disjunction and False
    # target are authored. Neither branch assumption is a global fact.
    if case not in CASES:
        raise ValueError("unknown case fixture")
    a, b = CASES[case]
    p, left = add_identity(memory, a, False)
    q, right = add_identity(memory, b, True)
    major = binary("or", binary("arrow", p, FALSE), binary("arrow", q, FALSE))
    return ContextualDiscovery(memory, [major], FALSE), [(p, left), (q, right)]


def _metered(check_cap, work_cap, action):
    meter = Meter(general_theorem.check, Budget.tick, check_cap, work_cap)

    def tick(budget, amount=1):
        return meter.tick(budget, amount)

    with patch.object(general_theorem, "check", meter.check), patch.object(Budget, "tick", tick):
        try:
            result = action()
        except (ResourceLimitError, ReplayFailure, ValueError):
            result = {"status": "deferred", "verified_success": False}
    return {**result, "checker_calls": meter.checks,
            "checker_outcomes": dict(meter.outcomes), "charged_work_units": meter.work,
            "denied_checker_calls": meter.denied_checks,
            "denied_work_charges": meter.denied_work}


def _search(agenda, policy, steps, limits, max_replays, alternative_terms=False):
    events = []
    status = "step_cap"
    proof = None
    for _ in range(steps):
        event = agenda.step_refine(limits=limits, max_replays=max_replays,
                                   dependency_policy=policy, alternative_terms=alternative_terms)
        events.append(event)
        if event["status"] == "kernel_checked":
            try:
                agenda.context._checked(event["proof"], agenda.context._conditional)
                proof = event["proof"]
                status = "kernel_checked"
            except (ValueError, ReplayFailure, ResourceLimitError):
                status = "final_replay_failed_or_deferred"
            break
        if event["status"] in ("deferred", "unresolved"):
            status = event["status"]
            break
    counts = Counter(e["status"] for e in events)
    return {"status": status, "verified_success": proof is not None,
            "proof": proof, "steps": len(events), "events": dict(counts),
            "acquired": counts["obligation_acquired"],
            "refined": counts["branch_refined"],
            "direct_acquisition_edges": sum(e.get("direct_count_after", 0) for e in events),
            "dependency_trials": sum(e.get("dependency_trials", 0) for e in events)}


def compare(*, mode="library", case="original", replacement=False,
            autonomous_replacement=False,
            check_cap=4096, work_cap=5_000_000,
            steps=64, max_replays=1000, timeout=30):
    """Same library, graph, withdrawal and per-phase allowance in each arm.

    In library mode acquisitions must be discovered by the existing agenda.
    Preacquired mode isolates dependency selection with identical exact rows.
    After a fixed source withdrawal, report replay-gated retention and one
    bounded repair/retry/search phase. No success is credited without final
    exact replay inside its phase allowance. No automatic unquarantine.
    """
    if (type(autonomous_replacement) is not bool or
            (replacement and autonomous_replacement)):
        raise ValueError("choose at most one replacement policy")
    if mode not in MODES or case not in CASES or type(replacement) is not bool or any(type(x) is not int or x < 1 for x in
                              (check_cap, work_cap, steps, max_replays)):
        raise ValueError("invalid benchmark mode or budget")
    source = TheoremMemory(":memory:", timeout=timeout)
    try:
        ctx, pool = source_fixture(source, case)
        baseline = fingerprint(source)
        withdrawal = pool[0][1]
        # Freeze the alternate certificate before either arm, but admit it
        # only after withdrawal and inside the measured recovery allowance.
        target = pool[0][0]
        alternate = None
        if replacement:
            original_term = source._load(withdrawal)["recipe"]["term"]
            alternate_nodes = []
            left = _append(alternate_nodes, original_term)
            right = _append(alternate_nodes, target)
            alternate_nodes.append({"op": "ascribe", "left": left, "right": right})
            alternate = {"nodes": alternate_nodes, "root": len(alternate_nodes)-1}
        limits = Limits()
        runs = []
        for arm in ARMS:
            clone = TheoremMemory(":memory:", lean=source.lean, timeout=source.timeout)
            try:
                source.db.backup(clone.db)
                if fingerprint(clone) != baseline:
                    raise ValueError("case benchmark clone mismatch")
                agenda = CaseResearch(ContextualDiscovery(
                    clone, ctx._hypotheses, ctx._conclusion, profile=ctx.profile))
                if mode == "preacquired":
                    with clone.db:
                        for graph, rid in pool:
                            clone.db.execute(
                                "INSERT INTO case_research_acquisition VALUES(?,?,?,?,?)",
                                (agenda.project, agenda._obligation_key(graph),
                                 _json(graph), "checked", rid))
                initial = fingerprint(clone)
                if runs and initial != runs[0]["initial"]:
                    raise ValueError("different initial case agendas")
                first = _metered(check_cap, work_cap, lambda: _search(
                    agenda, arm, steps, limits, max_replays))
                before = agenda._state()
                # Same predeclared record ID regardless of arm outcomes.
                clone.quarantine(withdrawal, "controlled benchmark withdrawal")

                def recover():
                    repair = agenda.repair_quarantine(limits=limits, max_replays=max_replays)
                    if repair["status"] not in ("repaired", "unchanged"):
                        return {"status": repair["status"], "verified_success": False,
                                "repair": repair, "preserved_leaf_paths": None}
                    after = agenda._state()
                    preserved = sorted(p for p, n in before["nodes"].items()
                                       if n["status"] == "checked" and "major" not in n
                                       and after["nodes"].get(p) == n)
                    replacement_id = None
                    if replacement:
                        replacement_id = clone.admit(target, {"kind": "term", "term": alternate},
                                                     profile=agenda.context.profile)
                        checked = agenda.context._checked(replacement_id, target)
                        if replacement_id == withdrawal or checked["record"]["dependencies"]:
                            raise ValueError("replacement must be distinct and independent")
                    for leaf in repair["invalid_acquisitions"]:
                        agenda.retry_obligation(leaf)
                    result = _search(agenda, arm, steps, limits, max_replays,
                                     alternative_terms=autonomous_replacement)
                    if autonomous_replacement:
                        row = clone.db.execute(
                            "SELECT status,proof FROM case_research_acquisition "
                            "WHERE project=? AND obligation=?",
                            (agenda.project, agenda._obligation_key(target))).fetchone()
                        if row and row[0] == "checked":
                            replacement_id = row[1]
                            checked = agenda.context._checked(replacement_id, target)
                            if replacement_id == withdrawal or checked["record"]["dependencies"]:
                                raise ValueError("replacement must be distinct and independent")
                    return {**result, "repair": repair, "preserved_leaf_paths": preserved,
                            "replacement_record": replacement_id}

                second = _metered(check_cap, work_cap, recover)
                runs.append({"arm": arm, "initial": initial, "first": first,
                             "after_withdrawal": second,
                             "recovered_verified_success": bool(first["verified_success"]
                                                                and second["verified_success"])})
            finally:
                clone.close()
            if fingerprint(source) != baseline:
                raise ValueError("benchmark mutated source library")
        return {"schema": "mathos.case-recovery-benchmark/v1",
                "profile": INIT_PROFILE, "mode": mode, "case": case,
                "replacement": replacement, "autonomous_replacement": autonomous_replacement,
                "baseline": baseline,
                "goal": ctx.goal_id, "sources": provenance("nat_add_identities"),
                "pool": [rid for _, rid in pool], "withdrawal": withdrawal,
                "check_cap_per_phase": check_cap, "work_cap_per_phase": work_cap,
                "step_cap_per_phase": steps, "max_replays": max_replays,
                "per_check_timeout": timeout, "runs": runs,
                "generalization_certification": "NOT_CERTIFIED"}
    finally:
        source.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, default="library")
    parser.add_argument("--case", choices=CASES, default="original")
    parser.add_argument("--replacement", action="store_true")
    parser.add_argument("--autonomous-replacement", action="store_true")
    parser.add_argument("--check-cap", type=int, default=4096)
    parser.add_argument("--work-cap", type=int, default=5_000_000)
    parser.add_argument("--steps", type=int, default=64)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    print(json.dumps(compare(mode=args.mode, case=args.case, replacement=args.replacement,
                             autonomous_replacement=args.autonomous_replacement,
                             check_cap=args.check_cap,
                             work_cap=args.work_cap, steps=args.steps,
                             timeout=args.timeout), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
