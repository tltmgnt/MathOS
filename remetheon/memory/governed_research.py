"""Governed single-writer portfolio research and replayable receipts.

Receipts bind observed data, not authenticated historical execution.
Only fresh kernel replay establishes current proof validity.
"""
from dataclasses import asdict

from remetheon.memory.case_research import proof_portfolio, expand_proof_portfolio_multistep
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import ReplayFailure, _digest
from remetheon.proof_analysis.research_cost import limit_discovery_cost
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


def _snapshot(context, options):
    report = proof_portfolio(context, **options)
    return {k: report[k] for k in ("supports", "excluded", "minimum_withdrawal_count")}


def _identity(context):
    return {"goal": context.goal_id, "profile": context.profile,
            "conditional_graph": context.conditional_graph}


def run_governed_session(context, *, check_cap=512, work_cap=5_000_000,
                         replay_checks=128, replay_work=500_000, rounds=2,
                         allocation_policy="sequential", checker_weight=64,
                         max_discovery_steps=8, max_replays=1000,
                         max_candidates=32, max_sources=64, max_routes=64,
                         limits=None):
    """One bounded session with protected final-portfolio replay allowance.

    Initial replay and search share the nonreserved portion. Final replay
    can use only its reserved portion, even if search leaves unused budget.
    No success credit from search events alone. Search admissions persist,
    including admissions for which final replay could not be completed.
    """
    if not isinstance(context, ContextualDiscovery) or context.memory.db.in_transaction:
        raise ValueError("expected idle contextual discovery")
    if any(type(x) is not int or x < 0 for x in
           (check_cap, work_cap, replay_checks, replay_work, rounds)):
        raise ValueError("invalid session allowances")
    if replay_checks > check_cap or replay_work > work_cap:
        raise ValueError("reserve exceeds total allowance")
    if allocation_policy not in ("sequential", "adaptive", "cost_sensitive", "pareto"):
        raise ValueError("unsupported allocation policy")
    if any(type(x) is not int or x < 1 for x in (
            checker_weight, max_discovery_steps, max_replays,
            max_candidates, max_sources, max_routes)):
        raise ValueError("invalid search bounds")
    limits = Limits() if limits is None else limits
    options = dict(limits=limits, max_replays=max_replays, max_candidates=max_candidates)
    contract = {**_identity(context), "check_cap": check_cap, "work_cap": work_cap,
                "replay_checks": replay_checks, "replay_work": replay_work,
                "rounds": rounds, "allocation_policy": allocation_policy,
                "checker_weight": checker_weight, "max_discovery_steps": max_discovery_steps,
                "max_replays": max_replays, "max_candidates": max_candidates,
                "max_sources": max_sources, "max_routes": max_routes,
                "limits": asdict(limits)}
    initial = final = None
    events = []
    search_status = "round_limit"
    with limit_discovery_cost(check_cap=check_cap, work_cap=work_cap) as total:
        with limit_discovery_cost(check_cap=check_cap-replay_checks,
                                  work_cap=work_cap-replay_work) as search:
            try:
                initial = _snapshot(context, options)
                for _ in range(rounds):
                    event = expand_proof_portfolio_multistep(
                        context, **options, max_sources=max_sources, max_routes=max_routes,
                        max_discovery_steps=max_discovery_steps,
                        allocation_policy=allocation_policy, checker_weight=checker_weight)
                    events.append({k: event[k] for k in ("status", "proof", "reason",
                                                         "admitted_record") if k in event})
                    search_status = event["status"]
                    if search_status not in ("portfolio_expanded", "antecedent_step_limit"):
                        break
            except ResourceLimitError:
                search_status = "resource_deferred"
            except (ValueError, ReplayFailure):
                search_status = "replay_unusable"
        with limit_discovery_cost(check_cap=replay_checks, work_cap=replay_work) as replay:
            try:
                final = _snapshot(context, options)
            except (ValueError, ReplayFailure, ResourceLimitError):
                pass
        usage = total.snapshot()
    new = (sorted(set(final["supports"]) - set(initial["supports"]))
           if initial is not None and final is not None else None)
    body = {"schema": "mathos.governed-research-receipt/v1", "contract": contract,
            "initial": initial, "final": final, "search_status": search_status,
            "events": events, "new_verified_roots": new,
            "final_status": ("replay_deferred" if final is None else
                             "kernel_checked" if final["supports"] else "no_exportable_proof"),
            "usage": usage, "search_usage": search.snapshot(),
            "replay_usage": replay.snapshot(),
            "mathematical_certification": "NOT_CERTIFIED"}
    return {**body, "receipt_id": _digest(body)}


def replay_session_receipt(context, receipt, *, check_cap=128, work_cap=500_000,
                           limits=None, max_replays=1000, max_candidates=32):
    """Compare recorded final portfolio against current freshly replayed data.

    Does not authenticate prior costs, history, search behavior or timestamps.
    No recorded final portfolio is never a positive verification result.
    """
    body = {k: v for k, v in receipt.items() if k != "receipt_id"}
    if (body.get("schema") != "mathos.governed-research-receipt/v1"
            or _digest(body) != receipt.get("receipt_id")
            or any(body["contract"].get(k) != v for k, v in _identity(context).items())):
        raise ValueError("invalid receipt identity")
    with limit_discovery_cost(check_cap=check_cap, work_cap=work_cap) as allowance:
        try:
            current = _snapshot(context, dict(limits=limits, max_replays=max_replays,
                                              max_candidates=max_candidates))
            if body["final"] is None:
                status = "no_recorded_final"
            elif current != body["final"]:
                status = "stale_portfolio"
            else:
                status = "matched_checked_portfolio" if current["supports"] else "matched_empty_portfolio"
        except (ValueError, ReplayFailure, ResourceLimitError):
            status, current = "replay_deferred", None
    return {"receipt_id": receipt["receipt_id"], "status": status,
            "current": current, "usage": allowance.snapshot(),
            "historical_execution_authenticated": False}
