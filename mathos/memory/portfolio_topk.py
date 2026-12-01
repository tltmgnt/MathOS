"""Top-k residual certificate with optional concrete Lean kernel checking.

The model must be a finite incidence matrix, not raw theorem evidence.
Runtime Lean and its compiled imports must be trusted and provisioned by
the caller. No theorem-memory admission or withdrawal is performed.
"""
import os
from pathlib import Path
import subprocess
import tempfile

from mathos.memory.portfolio_kernel_model import make_certificate
from mathos.proof_analysis.tga_engine import Budget, Limits


def _residual(model, k, selected, limits):
    # Reuse the existing bounded model validation; separate work cap.
    initial = make_certificate(model, k, selected, limits=limits)
    if (len(model["routes"]) != len(set(model["routes"]))
            or len(selected) != len(set(selected))):
        raise ValueError("top-k certificate requires unique route IDs")
    budget = Budget(Limits() if limits is None else limits)
    chosen = set(selected)
    gains = {r: 0 for r in model["routes"]}
    for row in model["scenarios"]:
        budget.tick(1 + len(row["live"]))
        live = set(row["live"])
        if not live.intersection(chosen):
            for r in live.intersection(gains):
                budget.tick()
                gains[r] += row["weight"]
    return initial["lower"], gains


def make_topk_certificate(model, k, selected, *, limits=None):
    lower, gains = _residual(model, k, selected, limits)
    ranked = sorted(gains.values(), reverse=True)
    if not ranked or k > len(ranked):
        threshold = 0
    elif k == 0:
        threshold = ranked[0]
    else:
        threshold = ranked[k - 1]
    return {"selected": list(selected), "lower": lower, "threshold": threshold,
            "upper": lower + k * threshold +
                     sum(max(g - threshold, 0) for g in ranked)}


def check_topk_certificate(model, k, cert, *, limits=None):
    """Check a threshold witness, not the producer's sorting algorithm."""
    if type(cert) is not dict or any(
            type(cert.get(n)) is not int or cert[n] < 0
            for n in ("lower", "threshold", "upper")):
        raise ValueError("invalid certificate fields")
    lower, gains = _residual(model, k, cert.get("selected"), limits)
    tau = cert["threshold"]
    return (cert["lower"] == lower and
            cert["upper"] == lower + k * tau +
            sum(max(g - tau, 0) for g in gains.values()))


def lean_topk_expression(model, k, cert, *, limits=None):
    """Render validated natural-number literals only; no source interpolation."""
    check_topk_certificate(model, k, cert, limits=limits)

    def ns(values):
        return "[" + ", ".join(str(n) for n in values) + "]"

    rows = ", ".join("⟨" + str(row["weight"]) + ", " + ns(row["live"]) + "⟩"
                     for row in model["scenarios"])
    return ("PortfolioTopKCertificate.check ⟨" + ns(model["routes"]) +
            ", [" + rows + "]⟩ " + str(k) + " ⟨" + ns(cert["selected"]) +
            ", " + str(cert["lower"]) + ", " + str(cert["threshold"]) +
            ", " + str(cert["upper"]) + "⟩")


def kernel_check_topk(model, k, cert, *, lean_executable, lean_path,
                      timeout=30, limits=None):
    """Require a Lean proof by decide of the concrete checker equation.

    False arithmetic returns False. Missing tools, timeouts and rejected
    Lean proofs raise; none can be interpreted as successful verification.
    Caller must provision trusted compiled modules in lean_path. The
    subprocess timeout is not a complete OS-level resource sandbox.
    """
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("invalid kernel timeout")
    if not check_topk_certificate(model, k, cert, limits=limits):
        return False
    executable = Path(lean_executable).resolve(strict=True)
    imports = Path(lean_path).resolve(strict=True)
    if not executable.is_file() or not imports.is_dir():
        raise ValueError("invalid trusted Lean installation or import path")
    expression = lean_topk_expression(model, k, cert, limits=limits)
    source = "import PortfolioTopKCertificate\nexample : " + expression + \
             " = true := by decide\n"
    env = dict(os.environ, LEAN_PATH=str(imports))
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        subprocess.run([str(executable), str(path)], cwd=directory, env=env,
                       check=True, capture_output=True, text=True, timeout=timeout)
    return True
