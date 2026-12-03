"""Replay-gated reduction of explicitly selected contextual theorem records.

This optimizer constructs new immutable proofs. It never edits or quarantines
an original proof, and does not treat unsuccessful search as mathematical
necessity. Only direct selected record IDs are minimized; transitive
dependencies of retained records may still include a removed ID.
"""
from remetheon.memory.contextual_composition import prove_with_records
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.theorem_memory import ReplayFailure, _id
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _selected(context, proof):
    """Check the exact goal and the existing contextual combinator recipe."""
    item = context._checked(proof, context._conditional)
    recipe = item["record"]["recipe"]
    if recipe["kind"] == "term":
        return []
    if recipe["kind"] != "apply":
        raise ValueError("not an explicit contextual composition recipe")
    ids = recipe["arguments"]
    if len(ids) != len(set(ids)):
        raise ValueError("contextual source list must be unique")
    premises = []
    for rid in ids:
        source = context.memory.replay(rid)
        if source["record"]["profile"] != context.profile or source["term"] is None:
            raise ValueError("not an exportable same-profile source")
        premises.append(source["record"]["graph"])
    combined = ContextualDiscovery(context.memory, premises + context._hypotheses,
                                   context._conclusion, profile=context.profile)
    fn = combined._checked(recipe["function"], combined._conditional)
    if fn["record"]["recipe"]["kind"] != "term" or fn["record"]["dependencies"]:
        raise ValueError("expected a closed independent contextual combinator")
    return list(ids)


def minimize_records(context, proof, *, limits=None, max_trials=None, max_replays=1000):
    """Try deletion of each originally selected record once, in stored order.

    Accept only newly checked proofs of the same exact conditional goal,
    with precisely the reduced selected list. Retain the best checked
    incumbent on deferred search or trial exhaustion, after fresh replay.
    A replay failure of the incumbent itself returns no usable proof.
    Successful trial results and combinators may persist independently.
    The returned trial log is a search observation, not a proof of minimality.

    max_trials=None uses the finite original record count. Limits applies
    separately to selection work and each synthesis attempt; max_replays
    bounds each trial's selected pool, not total transitive kernel work.
    This API assumes the existing trusted single-writer memory.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    _id(proof)
    if max_trials is not None and (type(max_trials) is not int or max_trials < 0):
        raise ValueError("max_trials must be a nonnegative integer or None")
    if type(max_replays) is not int or max_replays < 1:
        raise ValueError("max_replays must be positive")
    if context.memory.db.in_transaction:
        raise ValueError("minimization requires no active transaction")
    limits = Limits() if limits is None else limits
    budget = Budget(limits)
    report = {"goal": context.goal_id, "conclusion": context.target_id,
              "scope": "conditional" if context._hypotheses else "unconditional",
              "original_proof": proof}
    try:
        original = _selected(context, proof)
    except (ValueError, ReplayFailure):
        return {**report, "status": "deferred", "optimization_status": "original_unusable",
                "trials": []}
    incumbent, selected, trials = proof, list(original), []
    outcome = "deletion_pass_complete"
    for rid in original:
        if max_trials is not None and len(trials) >= max_trials:
            outcome = "trial_limit"
            break
        try:
            budget.tick(1 + len(selected))
            reduced = [r for r in selected if r != rid]
            if len(reduced) > max_replays or len(reduced) > limits.max_nodes:
                raise ResourceLimitError("reduced record pool limit exceeded")
            candidate = prove_with_records(context, reduced, limits=limits,
                                           max_replays=max_replays)
        except ResourceLimitError:
            outcome = "deferred"
            break
        trial = {"removed_record": rid, "attempted_records": reduced,
                 "status": candidate["status"], "accepted": False}
        if candidate["status"] == "kernel_checked":
            try:
                proposed = candidate["proof"]
                if _selected(context, proposed) != reduced:
                    raise ValueError("reduced proof source mismatch")
                incumbent, selected = proposed, reduced
                trial.update(accepted=True, proof=incumbent)
            except (ValueError, ReplayFailure):
                trial["status"] = "candidate_replay_failed"
                outcome = "deferred"
        elif candidate["status"] == "deferred":
            outcome = "deferred"
        trials.append(trial)
        if outcome == "deferred":
            break
    # Never expose an old success observation as currently usable proof.
    try:
        if _selected(context, incumbent) != selected:
            raise ValueError("incumbent source mismatch")
    except (ValueError, ReplayFailure):
        return {**report, "status": "deferred", "optimization_status": "incumbent_unusable",
                "original_records": original, "trials": trials}
    return {**report, "status": "kernel_checked", "optimization_status": outcome,
            "proof": incumbent, "original_records": original,
            "selected_records": selected, "removed_records": [r for r in original if r not in selected],
            "direct_count_before": len(original), "direct_count_after": len(selected),
            "trials": trials, "selection_work_units": budget.work,
            "minimality_certification": "NOT_CERTIFIED"}
