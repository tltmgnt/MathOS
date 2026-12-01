"""Bounded finite branch search with local Lean-checked upper bounds.

The search partition is maintained in Python, not formally refined to Lean.
No theorem admission, record withdrawal or persistent checkpoint mutation.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from mathos.memory.portfolio_kernel_model import make_certificate
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _metrics(model, k, fixed, remaining, limits):
    # Existing validator checks natural IDs, model shape and capacity.
    initial = make_certificate(model, k, fixed, limits=limits)
    allowed = set(model["routes"])
    if (len(allowed) != len(model["routes"]) or type(remaining) is not list
            or len(fixed) != len(set(fixed))
            or any(type(r) is not int or r not in allowed for r in remaining)
            or len(remaining) != len(set(remaining))
            or set(fixed).intersection(remaining)):
        raise ValueError("invalid branch partition")
    budget = Budget(Limits() if limits is None else limits)
    chosen = set(fixed)
    gains = {r: 0 for r in remaining}
    attainable = initial["lower"]
    for row in model["scenarios"]:
        budget.tick(1 + len(row["live"]))
        live = set(row["live"])
        if not live.intersection(chosen):
            hits = live.intersection(gains)
            if hits:
                attainable += row["weight"]
            for r in hits:
                budget.tick()
                gains[r] += row["weight"]
    return initial["lower"], max(gains.values(), default=0), attainable


def make_branch_certificate(model, k, fixed, remaining, *, limits=None):
    lower, cap, attainable = _metrics(model, k, fixed, remaining, limits)
    return {"fixed": list(fixed), "remaining": list(remaining), "cap": cap,
            "upper": min(attainable, lower + (k - len(fixed)) * cap)}


def check_branch_certificate(model, k, cert, *, limits=None):
    if (type(cert) is not dict or any(type(cert.get(n)) is not int or cert[n] < 0
                                     for n in ("cap", "upper"))):
        raise ValueError("invalid branch certificate")
    fixed, remaining = cert.get("fixed"), cert.get("remaining")
    lower, cap, attainable = _metrics(model, k, fixed, remaining, limits)
    return (cert["cap"] >= cap and cert["upper"] ==
            min(attainable, lower + (k - len(fixed)) * cert["cap"]))


def kernel_check_branch(model, k, cert, *, lean_executable, lean_path,
                        timeout=30, limits=None):
    """Prove the concrete local branch checker equation using trusted Lean."""
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("invalid kernel timeout")
    if not check_branch_certificate(model, k, cert, limits=limits):
        return False
    executable = Path(lean_executable).absolute()
    imports = Path(lean_path).resolve(strict=True)
    if not executable.is_file() or not imports.is_dir():
        raise ValueError("invalid trusted Lean installation or import path")

    def ns(values):
        return "[" + ", ".join(str(n) for n in values) + "]"

    rows = ", ".join("⟨" + str(row["weight"]) + ", " + ns(row["live"]) + "⟩"
                     for row in model["scenarios"])
    expression = ("PortfolioBranchPruning.branchCheck ⟨" + ns(model["routes"]) +
                  ", [" + rows + "]⟩ " + str(k) + " ⟨" + ns(cert["fixed"]) +
                  ", " + ns(cert["remaining"]) + ", " + str(cert["cap"]) +
                  ", " + str(cert["upper"]) + "⟩")
    source = "import PortfolioBranchPruning\nexample : " + expression + " = true := by decide\n"
    env = dict(os.environ, LEAN_PATH=str(imports))
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        subprocess.run([str(executable), str(path)], cwd=directory, env=env,
                       check=True, capture_output=True, text=True, timeout=timeout)
    return True


def branch_search(model, k, *, verify, max_nodes=64, limits=None):
    """DFS over disjoint include/exclude branches, with bounded expansion.

    Verify each pruned branch and each remaining frontier bound before
    returning. A failed check raises, not a partial success. The caller
    supplies a verifier; this function alone does not imply kernel use.
    Python maintains search coverage and the incumbent. A zero gap is
    exact for this finite modeled search, not a global proof-search claim.
    """
    if type(max_nodes) is not int or max_nodes < 0 or not callable(verify):
        raise ValueError("invalid search policy")
    budget = Budget(Limits() if limits is None else limits)
    if max_nodes > budget.limits.max_nodes:
        raise ResourceLimitError("search expansion cap exceeds node limit")
    make_certificate(model, k, [], limits=limits)
    routes = sorted(model["routes"])
    root = make_branch_certificate(model, k, [], routes, limits=limits)
    stack = [root]
    lower, selected, expanded, pruned, checks = 0, [], 0, 0, 0

    def checked(cert):
        nonlocal checks
        budget.tick(1 + len(cert["fixed"]) + len(cert["remaining"]))
        if verify(model, k, cert) is not True:
            raise ValueError("branch bound verification failed")
        checks += 1

    while stack and expanded < max_nodes:
        cert = stack.pop()
        fixed, remaining = cert["fixed"], cert["remaining"]
        budget.tick(1 + len(fixed) + len(remaining))
        expanded += 1
        score = make_certificate(model, k, fixed, limits=limits)["lower"]
        if score > lower:
            lower, selected = score, list(fixed)
        if cert["upper"] <= lower:
            checked(cert)
            pruned += 1
            continue
        if not remaining or len(fixed) == k:
            # Terminal branches must have exactly their feasible score.
            raise ValueError("inconsistent terminal branch bound")
        if len(stack) + 2 > budget.limits.max_frontier:
            raise ResourceLimitError("branch frontier limit exceeded")
        r, tail = remaining[0], remaining[1:]
        stack.append(make_branch_certificate(model, k, fixed, tail, limits=limits))
        stack.append(make_branch_certificate(model, k, fixed + [r], tail, limits=limits))
    upper = lower
    for cert in stack:
        checked(cert)
        upper = max(upper, cert["upper"])
    return {"lower": lower, "upper": upper, "selected": selected,
            "absolute_gap_bound": upper - lower, "expanded": expanded,
            "pruned": pruned, "frontier_size": len(stack), "verified_bounds": checks,
            "reason": "interval_closed" if upper == lower else "node_limit",
            "work_units": budget.work, "mathematical_certification": "NOT_CERTIFIED"}


def kernel_branch_search(model, k, *, lean_executable, lean_path,
                         max_nodes=64, timeout=30, limits=None):
    """Use actual trusted Lean for every consumed local upper bound."""
    def verify(m, capacity, cert):
        return kernel_check_branch(m, capacity, cert,
            lean_executable=lean_executable, lean_path=lean_path,
            timeout=timeout, limits=limits)
    return branch_search(model, k, verify=verify, max_nodes=max_nodes, limits=limits)
