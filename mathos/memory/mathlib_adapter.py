"""Pinned Mathlib replay for UMIR theorem obligations.

The caller supplies a trusted checkout of the exact Mathlib revision and its
built dependencies. This is not a sandbox for untrusted build artifacts.
Only data-only graphs, reviewed constant names and fixed tactic templates
enter generated Lean source. All conclusions are exact formal goals.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from mathos.memory.universal_ir import INIT_CONSTANTS, render
from mathos.memory.general_theorem import STRATEGIES, THEOREM
from mathos.research.lean_first import _parse_axioms

MATHLIB_REV = "4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84"
LEAN_TOOLCHAIN = "leanprover/lean4:v4.14.0"
PROFILE = "mathlib4-4.14.0/" + MATHLIB_REV

# Initial reviewed symbols. Extending this catalog requires code review,
# not a mathematical size/depth change. The kernel is the type authority.
MATHLIB_CONSTANTS = INIT_CONSTANTS | frozenset({
    "Real", "Rat", "Complex", "Set", "Finset", "Filter", "Polynomial",
    "Matrix", "Submodule", "Ideal", "RingHom", "LinearMap",
    "TopologicalSpace", "Continuous", "MeasurableSpace", "Measurable",
    "MeasureTheory.Measure", "CategoryTheory.Category",
    "HAdd.hAdd", "HMul.hMul", "HSub.hSub", "Neg.neg", "LE.le", "LT.lt",
    "Nat.cast", "Int.cast", "Inv.inv", "ite", "Fin.val", "HDiv.hDiv", "HPow.hPow",
    "Set.Subset", "Set.inter", "Set.union", "min", "max", "Nat.min", "Nat.max",
    "Finset.range", "Finset.sum",
    "Prod.fst", "Prod.snd", "Sum.inl", "Sum.inr",
    "Subtype.val", "Quot", "Quot.mk", "Unit",
    "add_comm", "add_assoc", "mul_comm", "mul_assoc", "mul_add", "add_mul",
    "add_left_comm", "mul_left_comm", "le_refl", "le_trans",
})
MATHLIB_STRATEGIES = {**STRATEGIES,
    "ring": "intros; ring",
    "rational_ring": "intros; norm_num <;> ring",
    # UMIR emits explicit numeric casts; normalize them before linarith.
    "linear_arithmetic": "intros; norm_num at * <;> linarith",
    "nonlinear_arithmetic": "intros; nlinarith",
    "normalize_numbers": "intros; norm_num",
    "closed_numeric_refutation": "norm_num",
    "library_search": "intros; exact?",
    "nat_induction": ("intro n\n  induction n with\n"
                      "  | zero => rfl\n"
                      "  | succ n ih => exact congrArg Nat.succ ih"),
    # UMIR emits explicit Nat.add/Nat.mul; expose the overloaded operators
    # before omega so nested linear arithmetic is not treated as opaque atoms.
    "nat_linear": ("intros; first | omega | "
                   "(simp only [Nat.add_eq, Nat.mul_eq, Nat.mul_add, "
                   "Nat.zero_add, Nat.add_zero, Nat.zero_mul, Nat.mul_zero, "
                   "Nat.one_mul, Nat.mul_one] at *; omega)"),
    # Values lie in Int; the index and Finset.range remain natural.
    "signed_sum_induction": ("intro n\n  induction n with\n"
                             "  | zero => norm_num [Finset.range_zero] <;> ring\n"
                             "  | succ n ih =>\n"
                             "    rw [Finset.sum_range_succ, mul_add, ih]\n"
                             "    simp only [Nat.cast_succ]\n"
                             "    norm_num <;> ring"),
    "nat_sum_induction": ("intro n\n  induction n with\n"
                          "  | zero => norm_num [Finset.range_zero]\n"
                          "  | succ n ih =>\n"
                          "    simp only [Nat.succ_eq_add_one, Finset.sum_range_succ, Nat.mul_add, ih]\n"
                          "    all_goals ring"),
}
_VERSION = re.compile(r"^Lean \(version 4\.14\.0(?:,|\))")


def contract(graph):
    goal = render(graph, allowed_constants=MATHLIB_CONSTANTS)
    canonical = json.dumps(graph, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    identity = hashlib.sha256((PROFILE + "\n" + canonical + "\n" + goal).encode()).hexdigest()
    return {"id": identity, "profile": PROFILE, "goal": goal}


def _normalize_real_zero(text):
    """Normalize the fixed real-zero syntax emitted by both reviewed renderers."""
    return (text.replace("((_root_.«Nat».«cast» (0 : Nat)) : _root_.«Real»)", "(0 : ℝ)")
                .replace("((Nat.cast (0 : Nat)) : Real)", "(0 : ℝ)")
                .replace("(Nat.cast (0 : Nat) : ℝ)", "(0 : ℝ)"))


def _generated_source(goal, proof):
    # Keep the contract and the checked theorem's statement unchanged.
    # The separate helper avoids elaborating a large tactic proof inside
    # a simpa term. The kernel must verify both declarations and the bridge.
    normalized = _normalize_real_zero(goal)
    proof = _normalize_real_zero(proof)
    # These machine-generated tactics deliberately support zero or many
    # subgoals and alternative proof paths. Style warnings about a path
    # not taken do not indicate a kernel error. Keep warningAsError and
    # the axiom audit enabled; scope exceptions to generated declarations.
    options = ("set_option maxHeartbeats 2000000 in\n"
               "set_option linter.unusedVariables false in\n"
               "set_option linter.unnecessarySeqFocus false in\n"
               "set_option linter.unreachableTactic false in\n"
               # An earlier tactic can solve the goal before a fallback runs.
               "set_option linter.unusedTactic false in\n")
    source = ("import Mathlib\nset_option autoImplicit false\n"
              "set_option warningAsError true\nnamespace MathOSUMIR\n")
    if normalized != goal:
        source += (options + "private theorem generated : " + normalized
                   + " := " + proof + "\n"
                   + options + "theorem checked : " + goal
                   + " := by\n  simpa only [Nat.cast_zero] using generated\n")
    else:
        source += options + "theorem checked : " + goal + " := " + proof + "\n"
    return source + "end MathOSUMIR\n#print axioms " + THEOREM + "\n"


def _source(goal, proof_term, strategy):
    if (proof_term is None) == (strategy is None):
        raise ValueError("specify exactly one proof term or strategy")
    if strategy is not None:
        if type(strategy) is not str or strategy not in MATHLIB_STRATEGIES:
            raise ValueError("unknown reviewed Mathlib strategy")
        proof = "by\n  " + MATHLIB_STRATEGIES[strategy]
        if strategy in ("normalize_numbers", "closed_numeric_refutation", "rational_ring",
                        "signed_sum_induction", "linear_arithmetic"):
            return _generated_source(goal, proof)
        if strategy == "ring" and _normalize_real_zero(goal) != goal:
            return _generated_source(goal, proof)
    else:
        proof = render(proof_term, allowed_constants=MATHLIB_CONSTANTS)
    return ("import Mathlib\nset_option autoImplicit false\n"
            "set_option warningAsError true\n"
            "namespace MathOSUMIR\n"
            # Generated terms and tactics may validly ignore hypotheses.
            # Match the Init adapter; keep all other warnings and axiom checks.
            "set_option linter.unusedVariables false in\n"
            "theorem checked : " + goal + " := " + proof + "\n"
            "end MathOSUMIR\n#print axioms " + THEOREM + "\n")


def _run(argv, root, timeout):
    return subprocess.run(argv, cwd=root, text=True, capture_output=True,
                          check=False, timeout=timeout,
                          env={k: v for k, v in os.environ.items()
                               if k not in ("LEAN_PATH", "LEAN_SRC_PATH")})


def _checked(argv, root, timeout):
    p = _run(argv, root, timeout)
    if p.returncode:
        raise RuntimeError("environment check failed: " + (p.stdout + p.stderr)[-2000:])
    return p.stdout.strip()


def _environment(root, timeout):
    root = Path(root).resolve()
    if _checked(["git", "rev-parse", "--show-toplevel"], root, timeout) != str(root):
        raise RuntimeError("expected the trusted Mathlib checkout root")
    head = _checked(["git", "rev-parse", "HEAD"], root, timeout)
    if head != MATHLIB_REV:
        raise RuntimeError("Mathlib checkout revision mismatch")
    if _checked(["git", "status", "--porcelain", "--untracked-files=no"], root, timeout):
        raise RuntimeError("tracked Mathlib checkout is modified")
    if (root / "lean-toolchain").read_text().strip() != LEAN_TOOLCHAIN:
        raise RuntimeError("Mathlib toolchain mismatch")
    manifest = (root / "lake-manifest.json").read_bytes()
    version = _checked(["lake", "env", "lean", "--version"], root, timeout)
    if not _VERSION.match(version):
        raise RuntimeError("Lean version mismatch")
    return root, {"mathlib_revision": head, "lean_version": version,
                  "manifest_sha256": hashlib.sha256(manifest).hexdigest()}


def check(graph, *, mathlib_root, proof_term=None, strategy=None, preordering=None, root_cover=None, univariate_qe=None, polynomial_witness=None, dependent_strategy=None, implicit_root_strategy=None, parameter_partition=None, composition=None, timeout=None):
    if timeout is not None and (type(timeout) not in (int, float) or timeout <= 0):
        raise ValueError("invalid timeout")
    claim = contract(graph)
    if preordering is None and root_cover is None and univariate_qe is None and polynomial_witness is None and dependent_strategy is None and implicit_root_strategy is None and parameter_partition is None and composition is None:
        source = _source(claim["goal"], proof_term, strategy)
    else:
        if proof_term is not None or strategy is not None or sum(v is not None for v in (preordering,root_cover,univariate_qe,polynomial_witness,dependent_strategy,implicit_root_strategy,parameter_partition,composition))!=1:
            raise ValueError("generated proof must be the sole recipe")
        if composition is not None:
            from mathos.memory.kernel_composition import translate
            if type(composition) is not dict or set(composition)!={"recipe","records"}:
                raise ValueError("invalid composition packet")
            expected, proof = graph, translate(graph,composition["recipe"],composition["records"])
        elif parameter_partition is not None:
            from mathos.memory.kernel_parameter_partitions import translate
            expected, proof = translate(parameter_partition)
        elif implicit_root_strategy is not None:
            from mathos.memory.kernel_implicit_root_strategies import translate
            expected, proof = translate(implicit_root_strategy)
        elif dependent_strategy is not None:
            from mathos.memory.kernel_dependent_strategies import translate
            expected, proof = translate(dependent_strategy)
        elif polynomial_witness is not None:
            from mathos.memory.kernel_parameter_witnesses import translate
            expected, proof = translate(polynomial_witness)
        elif univariate_qe is not None:
            from mathos.memory.kernel_univariate_qe import translate
            expected, proof = translate(univariate_qe)
        elif root_cover is not None:
            from mathos.memory.kernel_root_cover import translate
            if type(root_cover) is not dict or set(root_cover)!={"certificate","decision"}:
                raise ValueError("invalid root cover recipe")
            expected, proof = translate(root_cover["certificate"],root_cover["decision"])
        else:
            from mathos.memory.kernel_algebraic import translate
            expected, proof = translate(preordering)
        if expected != graph:
            raise ValueError("algebraic certificate targets a different goal")
        source = _generated_source(claim["goal"], proof)
    result = {**claim, "strategy": strategy,
              "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
              "semantic_review": "not_performed"}
    try:
        root, environment = _environment(mathlib_root, timeout)
    except subprocess.TimeoutExpired:
        return {**result, "status": "deferred", "diagnostic": "environment timeout"}
    except (OSError, RuntimeError) as exc:
        return {**result, "status": "unavailable", "diagnostic": str(exc)}
    with tempfile.TemporaryDirectory(prefix="mathos-mathlib-") as directory:
        path = Path(directory) / "Check.lean"
        path.write_text(source, encoding="utf-8")
        try:
            p = _run(["lake", "env", "lean", str(path)], root, timeout)
            if p.returncode or path.read_text(encoding="utf-8") != source:
                return {**result, "status": "rejected", "diagnostic": p.stdout + p.stderr}
            axioms = _parse_axioms(p.stdout, THEOREM)
            _, after = _environment(root, timeout)
            if after != environment:
                raise RuntimeError("environment changed during replay")
        except subprocess.TimeoutExpired:
            return {**result, "status": "deferred", "diagnostic": "replay timeout"}
        except (OSError, RuntimeError) as exc:
            return {**result, "status": "rejected", "diagnostic": str(exc)}
    return {**result, **environment, "status": "kernel_checked",
            "transitive_axioms": axioms}


def search(graph, *, mathlib_root, strategies=tuple(MATHLIB_STRATEGIES), timeout=None):
    """Lazy search; exhaustion does not establish falsity."""
    for strategy in strategies:
        result = check(graph, mathlib_root=mathlib_root, strategy=strategy, timeout=timeout)
        yield result
        if result["status"] in ("kernel_checked", "unavailable"):
            return
