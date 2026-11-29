import Mathlib

namespace MathOS.NSLyapunov

/-- A weighted quadratic derivative and a spectral gap give decay. -/
theorem decay_margin (D E nu lam : ℝ)
    (hn : 0 ≤ nu) (h : lam*E ≤ D) :
    -2*nu*D + 2*nu*lam*E ≤ 0 := by
  nlinarith [mul_le_mul_of_nonneg_left h (show 0 ≤ 2*nu by positivity)]

/-- The derivative algebra for the exponentially weighted metric. -/
theorem time_metric (E D nu lam t : ℝ)
    (hn : 0 ≤ nu) (h : lam*E ≤ D) :
    Real.exp (2*nu*lam*t)*(-2*nu*D+2*nu*lam*E) ≤ 0 :=
  mul_nonpos_of_nonneg_of_nonpos (Real.exp_nonneg _) (decay_margin D E nu lam hn h)

/-- Integration of a nonnegative dissipation gives a finite budget. -/
theorem dissipation_budget (E0 E1 D nu : ℝ)
    (hn : 0 < nu) (he : 0 ≤ E1) (h : E1+2*nu*D=E0) :
    D ≤ E0/(2*nu) := by
  apply (le_div_iff₀ (show 0 < 2*nu by positivity)).2
  nlinarith

/-- Weighted comparison transfers the dissipation budget to a mass budget. -/
theorem mass_budget (J D C E nu : ℝ)
    (hc : 0 ≤ C) (h : J ≤ C*D) (hd : D ≤ E/(2*nu)) :
    J ≤ C*(E/(2*nu)) :=
  h.trans (mul_le_mul_of_nonneg_left hd hc)

/-- An orthogonal projection minimizes squared distance. -/
theorem projection_minimum (d e : ℝ) :
    d^2 ≤ d^2+e^2 := by
  nlinarith [sq_nonneg e]

/-- Exact cancellation of a quadratic contribution leaves pure decay. -/
theorem cancellation_decay (L Q D nu : ℝ)
    (hl : L = -2*nu*D) (hq : Q = 0) :
    L+Q = -2*nu*D := by
  rw [hl,hq,add_zero]

end MathOS.NSLyapunov

#print axioms MathOS.NSLyapunov.decay_margin
#print axioms MathOS.NSLyapunov.time_metric
#print axioms MathOS.NSLyapunov.dissipation_budget
#print axioms MathOS.NSLyapunov.mass_budget
#print axioms MathOS.NSLyapunov.projection_minimum
#print axioms MathOS.NSLyapunov.cancellation_decay
