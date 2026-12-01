"""Opt-in Ω scheduling over fresh proof-agenda diagnostics.

Selection changes order only. No proof is admitted by the selector.
Fairness is conditional on continuing progress and stable eligibility.
"""
from collections import Counter, deque

from mathos.proof_analysis.tga_engine import ResourceLimitError


def choose(report):
    """Return one eligible action, or None; pure, deterministic ranking."""
    meta = report["scheduling"]
    root = report["root"]
    children = {}
    for row in meta["retained_routes"]:
        children.setdefault(row["goal"], set()).update(row["recipe"]["goals"])
    depth, queue = {root: 0}, deque([root])
    while queue:
        goal = queue.popleft()
        for child in sorted(children.get(goal, ())):
            if child not in depth:
                depth[child] = depth[goal] + 1
                queue.append(child)
    family = report["planning"]["minimal_completion_sets"]
    size = min(map(len, family), default=0)
    shortest = Counter(g for route in family if len(route) == size for g in route)
    total = Counter(g for route in family for g in route)
    actions = []
    for row in meta["pending_expansions"]:
        actions.append({"kind": "expand", "goal": row["goal"],
                        "age": (row["order"], 0, 0)})
    for row in meta["ready_routes"]:
        actions.append({"kind": "route", "goal": row["goal"],
                        "route": row["route"], "recipe": row["recipe"],
                        "age": (row["goal_order"], 1, row["order"])})
    if not actions:
        return None
    def priority(action):
        goal = action["goal"]
        ready = action["kind"] == "route"
        tier = (0 if ready and goal == root else 1 if ready and goal in depth else
                2 if not ready and goal in depth else 3 if ready else 4)
        return (tier, -shortest[goal], -total[goal],
                depth.get(goal, float("inf")), action["age"])
    if meta["progress"] % 2 == 0:
        return dict(min(actions, key=lambda a: a["age"]), policy_turn="oldest")
    return dict(min(actions, key=priority), policy_turn="topology")


def step(plan, *, limits=None, max_replays=1000, alternative_terms=False):
    """Execute one selected action through existing replay-gated methods.

    This is for the existing trusted single-writer agenda. It does not
    accept an externally supplied report, nor promise a successful proof.
    """
    _, pointer = plan._read(plan.root)
    if pointer is not None:
        return plan.step()  # existing root replay/defer behavior
    try:
        report = plan.gap_snapshot(limits=limits, max_replays=max_replays)
    except ResourceLimitError:
        return {"status": "deferred", "goal": plan.root, "reason": "omega snapshot resource limit"}
    action = choose(report)
    if action is None:
        if report["unusable_proof_pointers"] or "function_replay_unusable" in report["excluded_routes"].values():
            return {"status": "deferred", "goal": plan.root, "reason": "omega replay unavailable"}
        return {"status": "unresolved", "goal": plan.root}
    goal = action["goal"]
    if action["kind"] == "expand":
        event = (plan._expand(goal, plan._read(goal)[0], alternative_terms=True, limits=limits)
                 if alternative_terms else plan._expand(goal, plan._read(goal)[0]))
    else:
        event = plan._attempt_route(action["route"], goal, action["recipe"])
        if event is None:
            return {"status": "deferred", "goal": plan.root, "reason": "omega route no longer ready"}
    return dict(event, policy_turn=action["policy_turn"])
