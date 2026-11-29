import Mathlib

namespace MathOS.NSMollified

/-- A multiplier in [0,1] contracts squared amplitudes. -/
theorem multiplier_contraction (m x : ℝ) (hm : 0 ≤ m) (h1 : m ≤ 1) :
    (m*x)^2 ≤ x^2 := by
  have h : m^2 ≤ 1 := by
    nlinarith [mul_nonneg hm (sub_nonneg.mpr h1)]
  nlinarith [mul_le_mul_of_nonneg_right h (sq_nonneg x)]

/-- A bounded multiplier defect converts a first-order bound into a squared bound. -/
theorem smoothing_error (m x : ℝ) (hm : 0 ≤ m) (h1 : m ≤ 1)
    (h : 1-m ≤ x) : (1-m)^2 ≤ x := by
  nlinarith [mul_nonneg hm (sub_nonneg.mpr h1)]

/-- The resolvent's first-power defect has the required estimate. -/
theorem resolvent_defect (x : ℝ) (hx : 0 ≤ x) :
    1 - 1/(1+x) ≤ x := by
  have hpos : 0 < 1+x := by linarith
  have h : 1/(1+x) ≥ 1-x := by
    apply (le_div_iff₀ hpos).2
    nlinarith [sq_nonneg x]
  linarith

/-- Multiplying two quantities with nonnegative upper bounds. -/
theorem leakage_product (A B H R : ℝ)
    (ha : 0 ≤ A) (hb : 0 ≤ B) (hA : A ≤ H) (hB : B ≤ R) :
    A*B ≤ H*R := by
  exact (mul_le_mul_of_nonneg_right hA hb).trans
    (mul_le_mul_of_nonneg_left hB (ha.trans hA))

/-- A squared inverse-cutoff estimate yields an arbitrarily small work bound. -/
theorem cutoff_tolerance (C N e : ℝ)
    (hN : 0 < N) (h : C ≤ e^2*N^2) :
    C/N^2 ≤ e^2 :=
  (div_le_iff₀ (by positivity)).2 h

end MathOS.NSMollified

#print axioms MathOS.NSMollified.multiplier_contraction
#print axioms MathOS.NSMollified.smoothing_error
#print axioms MathOS.NSMollified.resolvent_defect
#print axioms MathOS.NSMollified.leakage_product
#print axioms MathOS.NSMollified.cutoff_tolerance
