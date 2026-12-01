"""Emit an exact scalar refinement of a replayed Wiener small-data certificate."""
from pathlib import Path

from mathos.research.analytic_intervals import unpack
from mathos.research.navier_stokes_continuation import small_data, verify_small_data


def render(initial, viscosity, order, radius, certificate):
    if not verify_small_data(initial, viscosity, order, radius, certificate):
        raise ValueError("certificate replay failed")
    bound = certificate["bound"]
    if bound["status"] != "global_mild_solution":
        raise ValueError("small-data conditions are unresolved")

    def real(key):
        value = unpack(bound[key])
        return f"(({value.numerator} : ℝ) / {value.denominator})"

    m, nu, b, k, q = map(real, ("initial_norm_bound", "viscosity", "radius",
                                 "integrated_smoothing_bound", "contraction_factor"))
    return f"""import Mathlib

namespace MathOS.CertificateReplay

-- M is the Python-replayed bound at Wiener order {order}.
-- The caller must establish the norm bound and the analytic continuation rule.
theorem tail (actualNorm : ℝ) (pathNorm : ℝ → ℝ)
    (initial_bound : actualNorm ≤ {m})
    (analytic_rule : actualNorm + (18 / {nu}) * {b}^2 ≤ {b} →
        2 * (18 / {nu}) * {b} < 1 →
        ∀ t : ℝ, 0 ≤ t → pathNorm t ≤ {b} * Real.exp (-{nu} * t / 2)) :
    ∀ t : ℝ, 0 ≤ t → pathNorm t ≤ {b} * Real.exp (-{nu} * t / 2) := by
  have smoothing : 18 / {nu} = {k} := by norm_num
  have factor : 2 * {k} * {b} = {q} := by norm_num
  have invariant : actualNorm + (18 / {nu}) * {b}^2 ≤ {b} := by
    rw [smoothing]
    exact (add_le_add_right initial_bound ({k} * {b}^2)).trans (by norm_num)
  have contracts : 2 * (18 / {nu}) * {b} < 1 := by
    rw [smoothing, factor]
    norm_num
  exact analytic_rule invariant contracts

-- Without the input bound, even scalar ball invariance fails for some M.
theorem missing_bound : ¬ ∀ M : ℝ, M + {k} * {b}^2 ≤ {b} := by
  intro h
  have bad := h ({b} + 1)
  norm_num at bad

end MathOS.CertificateReplay
#print axioms MathOS.CertificateReplay.tail
#print axioms MathOS.CertificateReplay.missing_bound
"""


def example():
    initial = [{"k": [k, 0, 0], "j": 0, "u": [[0, 0], ["1/10000", 0], [0, 0]]}
               for k in (-1, 1)]
    return initial, 1, 2, "1/100"


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    inputs = example()
    args.output.write_text(render(*inputs, small_data(*inputs)), encoding="utf-8")
