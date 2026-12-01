"""Replay-bound finite portfolio intervals; no new theorem admission.

A digest is an identity/integrity check, not an authority or signature.
Verification always reconstructs the model from the caller's live context.
"""
from mathos.memory.case_research import proof_portfolio
from mathos.memory.portfolio_kernel_model import (
    compile_model, make_certificate, check_certificate)
from mathos.memory.theorem_memory import _digest
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _binding(context, scenarios, k, limits, max_replays, max_candidates):
    if type(k) is not int or k < 0:
        raise ValueError("invalid capacity")
    portfolio = proof_portfolio(context, limits=limits, max_replays=max_replays,
                                max_candidates=max_candidates)
    supports = portfolio["supports"]
    model = compile_model(supports, scenarios, limits=limits)
    manifest = {
        "schema": "mathos.replay-bound-portfolio/v1",
        "goal": portfolio["goal"], "profile": context.profile, "capacity": k,
        "supports": {r: sorted(set(supports[r])) for r in sorted(supports)},
        "scenarios": {n: [sorted(set(scenarios[n][0])), scenarios[n][1]]
                      for n in sorted(scenarios)},
        "root_ids": model["root_ids"], "scenario_names": model["scenario_names"],
        "routes": model["routes"], "incidence": model["scenarios"],
    }
    return manifest, _digest(manifest), model


def bind_certificate(context, scenarios, k, selected_records, *, limits=None,
                     max_replays=1000, max_candidates=32):
    """Freshly replay every included route and construct one bound packet."""
    manifest, identity, model = _binding(context, scenarios, k, limits,
                                        max_replays, max_candidates)
    if type(selected_records) is not list or any(
            type(r) is not str for r in selected_records):
        raise ValueError("invalid record selection")
    indices = {r: i for i, r in enumerate(model["root_ids"])}
    if (len(selected_records) > k or len(selected_records) != len(set(selected_records))
            or any(r not in indices for r in selected_records)):
        raise ValueError("infeasible record selection")
    certificate = make_certificate(model, k, [indices[r] for r in selected_records],
                                   limits=limits)
    return {"manifest": manifest, "model_id": identity,
            "certificate": certificate}


def compose_bound_certificates(context, scenarios, k, packets, *, limits=None,
                               max_replays=1000, max_candidates=32,
                               max_certificates=32):
    """Rebuild one live model, validate all packets and intersect intervals.

    Reject stale portfolios, mixed scenario/capacity identities, malformed
    packets and any arithmetic mismatch. This checks the Python predicate;
    it does not invoke Lean or claim formal translation refinement.
    Each replay, translation and certificate check has its own resource cap.
    A single-writer theorem-memory context is required by proof_portfolio.
    """
    if (type(max_certificates) is not int or max_certificates < 1
            or type(packets) is not list or not packets):
        raise ValueError("expected nonempty certificate collection")
    budget = Budget(Limits() if limits is None else limits)
    if len(packets) > min(max_certificates, budget.limits.max_nodes):
        raise ResourceLimitError("certificate collection limit exceeded")
    manifest, identity, model = _binding(context, scenarios, k, limits,
                                        max_replays, max_candidates)
    lower, upper, witness = 0, None, None
    component_bounds = []
    for packet in packets:
        budget.tick()
        if (type(packet) is not dict or packet.get("model_id") != identity
                or packet.get("manifest") != manifest):
            raise ValueError("stale or incompatible portfolio model")
        cert = packet.get("certificate")
        if not check_certificate(model, k, cert, limits=limits):
            raise ValueError("invalid arithmetic certificate")
        if len(cert["selected"]) != len(set(cert["selected"])):
            raise ValueError("duplicate selected record")
        if witness is None or cert["lower"] > lower:
            lower = cert["lower"]
            witness = [model["root_ids"][i] for i in cert["selected"]]
        upper = cert["upper"] if upper is None else min(upper, cert["upper"])
        component_bounds.append([cert["lower"], cert["upper"]])
    if lower > upper:
        raise ValueError("inconsistent certificate intersection")
    return {"model_id": identity, "lower": lower, "upper": upper,
            "selected_records": witness, "component_bounds": component_bounds,
            "absolute_gap_bound": upper - lower,
            "optimal_for_fixed_model": lower == upper,
            "status": "REPLAY_BOUND_INTERVAL_CHECKED",
            "mathematical_certification": "NOT_CERTIFIED"}
