"""Compress complete search partitions without trusting discarded branches."""
from mathos.memory.portfolio_branch_pruning import make_branch_certificate
from mathos.memory.portfolio_partition import partition_report, kernel_check_partition
from mathos.proof_analysis.tga_engine import Budget, Limits


def compact_partition(model, k, splits, selected, *, limits=None):
    """Collapse a subtree only when its parent bound fits the original upper.

    Preserve the independent feasible lower witness. This is a proposal;
    kernel_compact_partition verifies both full certificates in Lean.
    """
    before = partition_report(model, k, splits, selected, limits=limits)
    budget = Budget(Limits() if limits is None else limits)
    pending = set(splits)
    retained = []

    def walk(path, fixed, remaining):
        budget.tick(1 + len(fixed) + len(remaining))
        if path not in pending:
            return
        cert = make_branch_certificate(model, k, fixed, remaining, limits=limits)
        if cert["upper"] <= before["upper"]:
            return
        retained.append(path)
        r, tail = remaining[0], remaining[1:]
        walk(path + "1", fixed + [r], tail)
        walk(path + "0", fixed, tail)

    walk("", [], list(model["routes"]))
    retained.sort()
    after = partition_report(model, k, retained, before["selected"], limits=limits)
    if after["lower"] != before["lower"] or after["upper"] > before["upper"]:
        raise ValueError("compaction changed the promised interval")
    return {"splits": retained, "selected": after["selected"],
            "before": before, "after": after,
            "nodes_before": 2 * len(splits) + 1,
            "nodes_after": 2 * len(retained) + 1,
            "work_units": budget.work}


def kernel_compact_partition(model, k, splits, selected, *, lean_executable,
                             lean_path, timeout=30, limits=None):
    opts = dict(lean_executable=lean_executable, lean_path=lean_path,
                timeout=timeout, limits=limits)
    original = kernel_check_partition(model, k, splits, selected, **opts)
    proposal = compact_partition(model, k, splits, original["selected"], limits=limits)
    checked = kernel_check_partition(model, k, proposal["splits"],
                                     proposal["selected"], **opts)
    if (checked["lower"] != original["lower"] or
            checked["upper"] > original["upper"]):
        raise ValueError("checked compaction weakened interval")
    return {**proposal, "after": checked, "status": "KERNEL_CHECKED_COMPACTION",
            "mathematical_certification": "NOT_CERTIFIED"}
