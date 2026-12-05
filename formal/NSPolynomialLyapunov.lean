import Mathlib

open scoped BigOperators

namespace MathOS.NSPolynomialLyapunov

/-- A rational weighted square is nonnegative. -/
theorem weighted_square (w x : ℝ) (hw : 0 ≤ w) :
    0 ≤ w*x^2 := mul_nonneg hw (sq_nonneg x)

/-- Arbitrary finite sums of such squares are nonnegative. -/
theorem sos_nonnegative {ι : Type*} (s : Finset ι) (w x : ι → ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) :
    0 ≤ ∑ i ∈ s, w i*(x i)^2 := by
  exact Finset.sum_nonneg (fun i hi => weighted_square (w i) (x i) (hw i hi))

/-- Product closure of nonnegative factors. -/
theorem sos_product (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ a*b := mul_nonneg ha hb

/-- The local SOS identity implies dissipation within the sublevel. -/
theorem sublevel_decay (V R S T D c dV : ℝ)
    (hV : V ≤ R) (hS : 0 ≤ S) (hT : 0 ≤ T)
    (h : -dV-c*D = S+T*(R-V)) :
    dV+c*D ≤ 0 := by
  have hp := mul_nonneg hT (sub_nonneg.mpr hV)
  linarith

/-- The same identity gives the differential comparison used at the boundary. -/
theorem boundary_comparison (V R S T D c dV : ℝ)
    (hS : 0 ≤ S) (hD : 0 ≤ D) (hc : 0 ≤ c)
    (h : -dV-c*D = S+T*(R-V)) :
    dV ≤ T*(V-R) := by
  have hp := mul_nonneg hc hD
  nlinarith only [h,hS,hp]

/-- An integrated identity with nonnegative final value bounds dissipation. -/
theorem integral_budget (V0 V1 c D : ℝ)
    (hc : 0 < c) (hV : 0 ≤ V1) (h : V1+c*D ≤ V0) :
    D ≤ V0/c := by
  apply (le_div_iff₀ hc).2
  linarith [show D*c = c*D by ring]

end MathOS.NSPolynomialLyapunov

#print axioms MathOS.NSPolynomialLyapunov.weighted_square
#print axioms MathOS.NSPolynomialLyapunov.sos_nonnegative
#print axioms MathOS.NSPolynomialLyapunov.sos_product
#print axioms MathOS.NSPolynomialLyapunov.sublevel_decay
#print axioms MathOS.NSPolynomialLyapunov.boundary_comparison
#print axioms MathOS.NSPolynomialLyapunov.integral_budget
