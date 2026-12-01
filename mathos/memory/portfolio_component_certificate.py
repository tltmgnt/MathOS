"""Compose independently checked local finite capacity bounds.

The Lean checker works on the concatenated blocks. The Python normalizer
binds these blocks to the supplied model, dropping only zero-contribution
rows. Record replay and a formal refinement of that normalization are
separate obligations. Trusted Lean binary and imports are required.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from mathos.memory.portfolio_components import (
    _normalize, _check_partition, component_optimum)
from mathos.memory.portfolio_partition import partition_report
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def make_component_certificate(model, k, *, max_splits=16, limits=None):
    if type(k) is not int or k < 0 or type(max_splits) is not int or max_splits < 0:
        raise ValueError("invalid component certificate policy")
    limits = Limits() if limits is None else limits
    budget = Budget(limits)
    routes, rows = _normalize(model, budget)
    k = min(k, len(routes))
    optimum = component_optimum(model, k, limits=limits)
    groups = optimum["components"]
    local = _check_partition(routes, rows, groups, budget)
    blocks, entries, retained = [], 0, 0
    for group, scenarios in zip(groups, local):
        sub = {"routes": group, "scenarios": [
            {"weight": weight, "live": sorted(live)} for live, weight in scenarios]}
        table = []
        for a in range(k + 1):
            budget.tick()
            entries += 1
            if entries > limits.max_retained_sets:
                raise ResourceLimitError("component certificate table limit")
            splits, selected = [], []
            for _ in range(max_splits + 1):
                report = partition_report(sub, a, splits, selected, limits=limits)
                budget.tick(1 + len(report["leaves"]))
                selected = report["selected"]
                if report["lower"] == report["upper"] or len(splits) == max_splits:
                    break
                eligible = [(-c["upper"], p) for p, c in report["leaves"].items()
                            if c["upper"] > report["lower"] and c["remaining"]
                            and len(c["fixed"]) < a and len(p) < 64]
                if not eligible:
                    break
                splits.append(min(eligible)[1])
            retained += 2 * len(splits) + 1
            if retained > limits.max_nodes:
                raise ResourceLimitError("component certificate tree limit")
            table.append({"upper": report["upper"], "tree": report["tree"]})
        blocks.append({"model": sub, "entries": table})

    dp = [0] * (k + 1)
    for block in reversed(blocks):
        next_dp = []
        for cap in range(k + 1):
            budget.tick(cap + 1)
            next_dp.append(max(block["entries"][a]["upper"] + dp[cap-a]
                               for a in range(cap + 1)))
        dp = next_dp
    lower, upper = optimum["score"], dp[k]
    if lower > upper:
        raise ValueError("local bound excludes feasible global score")
    return {"capacity": k, "blocks": blocks, "selected": optimum["selected"],
            "lower": lower, "upper": upper, "entries": entries,
            "certificate_nodes": retained, "work_units": budget.work,
            "mathematical_certification": "NOT_CERTIFIED"}


def kernel_check_components(model, k, *, lean_executable, lean_path,
                            max_splits=16, timeout=30, limits=None):
    """Build a proposal and check the concrete composed equation in Lean.

    Returns only after successful Lean compilation. Separate stage work
    limits, no global wall-time bound or OS-level resource sandbox.
    """
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("invalid timeout")
    report = make_component_certificate(model, k, max_splits=max_splits, limits=limits)
    executable = Path(lean_executable).absolute()
    imports = Path(lean_path).resolve(strict=True)
    if not executable.is_file() or not imports.is_dir():
        raise ValueError("invalid trusted Lean installation or imports")

    def ns(values):
        return "[" + ", ".join(str(n) for n in values) + "]"

    def tree(t):
        if t[0] == "leaf":
            return "(.leaf " + str(t[1]) + " " + str(t[2]) + ")"
        return "(.split " + tree(t[1]) + " " + tree(t[2]) + ")"

    def block(b):
        m = b["model"]
        rows = ", ".join("⟨" + str(s["weight"]) + ", " + ns(s["live"]) + "⟩"
                         for s in m["scenarios"])
        entries = ", ".join("⟨" + str(e["upper"]) + ", " + tree(e["tree"]) + "⟩"
                            for e in b["entries"])
        return "⟨⟨" + ns(m["routes"]) + ", [" + rows + "]⟩, [" + entries + "]⟩"

    expression = ("PortfolioComponentCertificate.checkGlobalComponents [" +
                  ", ".join(block(b) for b in report["blocks"]) + "] " +
                  str(report["capacity"]) + " " + str(report["lower"]) + " " +
                  str(report["upper"]) + " " + ns(report["selected"]))
    source = "import PortfolioComponentCertificate\nexample : " + expression + " = true := by decide\n"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        subprocess.run([str(executable), str(path)], cwd=directory,
                       env=dict(os.environ, LEAN_PATH=str(imports)),
                       check=True, capture_output=True, text=True, timeout=timeout)
    return {**report, "status": "COMBINED_BLOCK_MODEL_KERNEL_CHECKED"}
