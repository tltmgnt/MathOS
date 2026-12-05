"""Emit an exact scalar refinement of a replayed Wiener small-data certificate."""
import hashlib
import json
import tempfile
from pathlib import Path

from remetheon.memory.mathlib_adapter import _environment, _run
from mathos.research.lean_first import _parse_axioms

from mathos.research.analytic_intervals import unpack
from mathos.research.navier_stokes_continuation import small_data, verify_small_data


def render(initial, viscosity, order, radius, certificate):
    if not verify_small_data(initial, viscosity, order, radius, certificate):
        raise ValueError("certificate replay failed")
    bound = certificate["bound"]
    if bound["status"] != "global_mild_solution":
        raise ValueError("small-data conditions are unresolved")

    def literal(encoded):
        value = unpack(encoded)
        return f"(({value.numerator} : ℝ) / {value.denominator})"

    norm_terms = []
    for row in certificate["initial"]:
        frequencies = " + ".join(f"abs ({v} : ℝ)" for v in row["k"])
        components = " + ".join(f"abs {literal(x)}" for pair in row["u"] for x in pair)
        norm_terms.append(f"(1 + {frequencies})^{order} * ({components})")
    finite_norm = " + ".join(norm_terms) or "(0 : ℝ)"
    m, nu, b, k = map(lambda key: literal(bound[key]), ("initial_norm_bound", "viscosity", "radius",
                                 "integrated_smoothing_bound",))
    return f"""import Mathlib.Data.Complex.Exponential
import Mathlib.Tactic.NormNum

namespace MathOS.CertificateReplay

-- M is the Python-replayed bound at Wiener order {order}.
-- The caller must establish the norm bound and the analytic continuation rule.
theorem coefficient_bound : {finite_norm} = {m} := by
  norm_num [abs_div]

theorem scalar_conditions :
    {m} + (18 / {nu}) * {b}^2 ≤ {b} ∧ 2 * (18 / {nu}) * {b} < 1 := by
  norm_num

theorem tail (actualNorm : ℝ) (pathNorm : ℝ → ℝ)
    (initial_bound : actualNorm ≤ {finite_norm})
    (analytic_rule : actualNorm + (18 / {nu}) * {b}^2 ≤ {b} →
        2 * (18 / {nu}) * {b} < 1 →
        ∀ t : ℝ, 0 ≤ t → pathNorm t ≤ {b} * Real.exp (-{nu} * t / 2)) :
    ∀ t : ℝ, 0 ≤ t → pathNorm t ≤ {b} * Real.exp (-{nu} * t / 2) := by
  have measured : actualNorm ≤ {m} := initial_bound.trans coefficient_bound.le
  have invariant := (add_le_add_right measured ((18 / {nu}) * {b}^2)).trans
    scalar_conditions.1
  have contracts := scalar_conditions.2
  exact analytic_rule invariant contracts

-- Without the input bound, even scalar ball invariance fails for some M.
theorem missing_bound : ¬ ∀ M : ℝ, M + {k} * {b}^2 ≤ {b} := by
  intro h
  have bad := h ({b} + 1)
  norm_num at bad

end MathOS.CertificateReplay
#print axioms MathOS.CertificateReplay.coefficient_bound
#print axioms MathOS.CertificateReplay.scalar_conditions
#print axioms MathOS.CertificateReplay.tail
#print axioms MathOS.CertificateReplay.missing_bound
"""


def example():
    initial = [{"k": [k, 0, 0], "j": 0, "u": [[0, 0], ["1/10000", 0], [0, 0]]}
               for k in (-1, 1)]
    return initial, 1, 2, "1/100"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def bind(inputs, certificate, mathlib_root):
    """Regenerate the only executable source from recomputed domain evidence."""
    expected = small_data(*inputs)
    if canonical(certificate) != canonical(expected):
        raise ValueError("certificate differs from canonical replay")
    source = render(*inputs, expected)
    root, environment = _environment(mathlib_root, None)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Binding.lean"
        path.write_text(source, encoding="utf-8")
        proc = _run(["lake", "env", "lean", "-DwarningAsError=true", str(path)], root, None)
        if proc.returncode:
            raise RuntimeError(proc.stdout + proc.stderr)
        if path.read_text(encoding="utf-8") != source or _environment(root, None)[1] != environment:
            raise RuntimeError("source or environment changed during replay")
    dependencies = {"coefficient_bound": [], "scalar_conditions": [],
                    "tail": ["coefficient_bound", "scalar_conditions", "initial_bound",
                                                       "analytic_rule"], "missing_bound": []}
    theorems = {}
    for name, requires in dependencies.items():
        declaration = source.split("theorem " + name + " ", 1)[1].split(" := by", 1)[0]
        full_name = "MathOS.CertificateReplay." + name
        theorems[name] = {"name": full_name, "declaration": "theorem " + name + " " + declaration,
                          "requires": requires, "transitive_axioms": _parse_axioms(proc.stdout, full_name)}
    body = {"schema": "mathos.ns-small-data-binding/v1", "inputs": list(inputs),
            "domain_certificate": certificate, "environment": environment,
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "theorems": theorems, "status": "kernel_checked",
            "hypotheses": {"initial_bound": "The actual initial Wiener norm is bounded by the replayed M.",
                           "analytic_rule": "Ball invariance and contraction imply the stated decay estimate."},
            "scope": "Scalar inequalities and conditional tail implication; the PDE rule is assumed."}
    return {**body, "binding_sha256": hashlib.sha256(canonical(body).encode()).hexdigest()}


def verify_binding(record, mathlib_root):
    fresh = bind(record["inputs"], record["domain_certificate"], mathlib_root)
    if canonical(record) != canonical(fresh):
        raise ValueError("binding differs from fresh kernel replay")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mathlib-root", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        if not args.mathlib_root:
            parser.error("--verify requires --mathlib-root")
        verify_binding(json.loads(args.output.read_text()), args.mathlib_root)
    else:
        inputs = example()
        cert = small_data(*inputs)
        result = (json.dumps(bind(inputs, cert, args.mathlib_root), indent=2) + "\n"
                  if args.mathlib_root else render(*inputs, cert))
        args.output.write_text(result, encoding="utf-8")
