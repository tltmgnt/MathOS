import Mathlib

open Filter
open scoped Topology BigOperators

namespace MathOS.CertifiedAnalysis

theorem geometric_limit (r : ℝ) (h : |r| < 1) :
    Tendsto (fun n : ℕ => r ^ n) atTop (𝓝 0) :=
  tendsto_pow_atTop_nhds_zero_of_abs_lt_one h

theorem geometric_converges (r : ℝ) (h : |r| < 1) :
    Summable (fun n : ℕ => r ^ n) :=
  summable_geometric_of_abs_lt_one h

theorem geometric_total (r : ℝ) (h : |r| < 1) :
    (∑' n : ℕ, r ^ n) = (1-r)⁻¹ :=
  tsum_geometric_of_abs_lt_one h

theorem reciprocal_limit :
    Tendsto (fun n : ℕ => 1 / ((n : ℝ) + 1)) atTop (𝓝 0) :=
  tendsto_one_div_add_atTop_nhds_zero_nat

/-- Mathlib indexes the series from zero, whose inverse-power term is zero
    for positive powers. The Python engine indexes positive integers. -/
theorem p_series_converges (p : ℕ) (h : 1 < p) :
    Summable (fun n : ℕ => ((n : ℝ)^p)⁻¹) :=
  Real.summable_nat_pow_inv.mpr h

theorem polynomial_derivative (p : Polynomial ℝ) (x : ℝ) :
    HasDerivAt (fun y => p.eval y) (p.derivative.eval x) x :=
  p.hasDerivAt x

/-- A common tail bound gives the Cauchy condition for two later values. -/
theorem cauchy_pair (a b l e : ℝ)
    (ha : |a-l| < e/2) (hb : |b-l| < e/2) :
    |a-b| < e := by
  calc
    |a-b| = |(a-l)+(l-b)| := by congr 1 <;> ring
    _ ≤ |a-l| + |l-b| := abs_add _ _
    _ < e := by rw [abs_sub_comm l b]; linarith

end MathOS.CertifiedAnalysis

#print axioms MathOS.CertifiedAnalysis.geometric_limit
#print axioms MathOS.CertifiedAnalysis.geometric_converges
#print axioms MathOS.CertifiedAnalysis.geometric_total
#print axioms MathOS.CertifiedAnalysis.reciprocal_limit
#print axioms MathOS.CertifiedAnalysis.p_series_converges
#print axioms MathOS.CertifiedAnalysis.polynomial_derivative
#print axioms MathOS.CertifiedAnalysis.cauchy_pair
