"""Replay structured UMIR obligations using the pinned Lean core.

Only data-only expressions, trusted constants and fixed tactic templates are
accepted. Do not run with an untrusted Lean binary or import environment.
Search failure is not evidence of falsity.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from remetheon.memory.universal_ir import INIT_CONSTANTS, obligation, render
from mathos.research.lean_first import _lean_executable, _parse_axioms

THEOREM = "MathOSUMIR.checked"
STRATEGIES = {
    "reflexivity": "rfl",
    "assumption": "intros; assumption",
    "intro_reflexivity": "intros; rfl",
    "simplify": "intros; simp",
    "decide": "decide",
    "split_assumption": "intros; constructor <;> assumption",
}


def _source(goal, proof_term, strategy):
    if (proof_term is None) == (strategy is None):
        raise ValueError("specify exactly one proof term or strategy")
    if strategy is not None:
        if type(strategy) is not str or strategy not in STRATEGIES:
            raise ValueError("unknown trusted strategy")
        term = "by\n  " + STRATEGIES[strategy]
    else:
        term = render(proof_term, allowed_constants=INIT_CONSTANTS)
    return ("import Init\nset_option autoImplicit false\n"
            "set_option warningAsError true\n"
            "namespace MathOSUMIR\n"
            # Generated proofs may validly ignore hypotheses (weakening).
            # Keep all other warnings fatal and retain kernel/axiom checks.
            "set_option linter.unusedVariables false in\n"
            "theorem checked : " + goal + " := " + term + "\n"
            "end MathOSUMIR\n#print axioms " + THEOREM + "\n")


def check(graph, *, proof_term=None, strategy=None, lean=None, timeout=None):
    """Return exact checked-goal evidence or an unresolved/rejected attempt.

    The default has no wall-clock cutoff for proof replay; the caller may
    supply a positive timeout. Timeouts never become negative theorems.
    """
    if timeout is not None and (type(timeout) not in (int, float) or timeout <= 0):
        raise ValueError("invalid timeout")
    claim = obligation(graph)
    source = _source(claim["goal"], proof_term, strategy)
    result = {**claim, "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
              "strategy": strategy, "semantic_review": "not_performed"}
    try:
        executable, version = _lean_executable(lean)
    except RuntimeError as exc:
        return {**result, "status": "unavailable", "diagnostic": str(exc)}
    executable = os.path.abspath(executable) if os.path.sep in executable else executable
    with tempfile.TemporaryDirectory(prefix="mathos-umir-") as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        try:
            proc = subprocess.run(
                [executable, str(path)], cwd=directory, capture_output=True,
                text=True, check=False, timeout=timeout,
                env={k: v for k, v in os.environ.items() if k != "LEAN_PATH"},
            )
        except subprocess.TimeoutExpired:
            return {**result, "status": "deferred", "diagnostic": "timeout"}
        except OSError as exc:
            return {**result, "status": "unavailable", "diagnostic": str(exc)}
        if proc.returncode or path.read_text(encoding="utf-8") != source:
            return {**result, "status": "rejected", "diagnostic": proc.stdout + proc.stderr}
        try:
            axioms = _parse_axioms(proc.stdout, THEOREM)
        except RuntimeError as exc:
            return {**result, "status": "rejected", "diagnostic": str(exc)}
        return {**result, "status": "kernel_checked", "lean_version": version,
                "transitive_axioms": axioms}


def search(graph, *, strategies=tuple(STRATEGIES), lean=None, timeout=None):
    """Yield every attempted strategy until a proof is independently checked."""
    for strategy in strategies:
        result = check(graph, strategy=strategy, lean=lean, timeout=timeout)
        yield result
        if result["status"] in ("kernel_checked", "unavailable"):
            return
