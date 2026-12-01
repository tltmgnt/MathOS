"""Bounded local certificate search over one immutable finite model."""
from mathos.memory.portfolio_kernel_model import make_certificate
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def tighten_certificates(model, k, selected, *, max_trials=32, limits=None):
    """Keep a best feasible lower witness and the smallest residual-cap upper.

    Try one-route additions and exchanges in deterministic order, restarting
    at strict lower-score improvements. Stop on equality, local exhaustion,
    or the trial cap. This is not globally complete or optimal search.
    Separate per-certificate work caps; no global wall-time bound.
    """
    budget = Budget(Limits() if limits is None else limits)
    if type(max_trials) is not int or max_trials < 0:
        raise ValueError("invalid trial limit")
    if max_trials >= budget.limits.max_nodes:
        raise ResourceLimitError("certificate trial history limit exceeded")
    initial = make_certificate(model, k, selected, limits=limits)
    if len(selected) != len(set(selected)):
        raise ValueError("duplicate selected route")
    routes = sorted(set(model["routes"]))
    lower_cert = upper_cert = initial
    seen = {tuple(sorted(selected))}
    history = [[initial["lower"], initial["upper"]]]
    trials = 0

    def neighbors(current):
        chosen = set(current)
        for added in routes:
            budget.tick()
            if added in chosen:
                continue
            if len(chosen) < k:
                yield tuple(sorted(chosen | {added}))
            for removed in sorted(chosen):
                budget.tick(1 + len(chosen))
                yield tuple(sorted((chosen - {removed}) | {added}))

    reason = "trial_limit"
    while trials < max_trials and lower_cert["lower"] < upper_cert["upper"]:
        improved = False
        for candidate in neighbors(lower_cert["selected"]):
            budget.tick(1 + len(candidate))
            if candidate in seen:
                continue
            if trials >= max_trials:
                break
            seen.add(candidate)
            trial = make_certificate(model, k, list(candidate), limits=limits)
            trials += 1
            if trial["upper"] < upper_cert["upper"]:
                upper_cert = trial
            if trial["lower"] > lower_cert["lower"]:
                lower_cert = trial
                improved = True
            lo, hi = lower_cert["lower"], upper_cert["upper"]
            if lo > hi:
                raise ValueError("inconsistent modeled interval")
            history.append([lo, hi])
            if lo == hi or improved or trials >= max_trials:
                break
        if lower_cert["lower"] == upper_cert["upper"]:
            break
        if not improved and trials < max_trials:
            reason = "local_exhaustion"
            break
    if lower_cert["lower"] == upper_cert["upper"]:
        reason = "interval_closed"
    return {"lower": lower_cert["lower"], "upper": upper_cert["upper"],
            "selected": lower_cert["selected"],
            "certificates": [lower_cert, upper_cert],
            "history": history, "trials": trials, "reason": reason,
            "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}


def tighten_replay_bound(context, scenarios, k, selected_records, *,
                         max_trials=32, limits=None, max_replays=1000,
                         max_candidates=32):
    """Reconstruct the model, search, and rebind both endpoint witnesses.

    Final composition freshly replays the portfolio again. Any intervening
    model change rejects the result rather than transferring old bounds.
    """
    from mathos.memory.portfolio_bound_certificates import (
        _binding, compose_bound_certificates)

    manifest, identity, model = _binding(context, scenarios, k, limits,
                                        max_replays, max_candidates)
    if type(selected_records) is not list or any(
            type(r) is not str for r in selected_records):
        raise ValueError("invalid selection")
    indices = {r: i for i, r in enumerate(model["root_ids"])}
    if any(r not in indices for r in selected_records):
        raise ValueError("unknown selected record")
    search = tighten_certificates(model, k, [indices[r] for r in selected_records],
                                  max_trials=max_trials, limits=limits)
    packets = [{"manifest": manifest, "model_id": identity, "certificate": c}
               for c in search["certificates"]]
    checked = compose_bound_certificates(
        context, scenarios, k, packets, limits=limits,
        max_replays=max_replays, max_candidates=max_candidates)
    return {"interval": checked, "history": search["history"],
            "trials": search["trials"], "reason": search["reason"],
            "packets": packets}
