import Mathlib

namespace MathOS.UnboundedQuartic

theorem wick_lower (x v : ℝ) :
    -6*v^2 ≤ x^4-6*v*x^2+3*v^2 := by
  nlinarith [sq_nonneg (x^2-3*v)]

theorem hessian_budget (j l v : ℝ) (hj : 6/7 ≤ j*v) (hl : 12*l*v^2 ≤ 1/4) :
    1/2 ≤ (j-12*l*v)*v := by nlinarith

theorem influence_budget : (2 : ℚ)/7 < 1/2 := by norm_num

theorem weighted_comparison (d b q : ℝ) (hd : 0 ≤ d)
    (hq : q ≤ 1/2) (h : d ≤ b+q*d) : d ≤ 2*b := by
  nlinarith [mul_nonneg hd (show 0 ≤ 1/2-q by linarith)]

theorem large_field (y v : ℝ) (hv : 0 ≤ v) (h : 6*v ≤ y) :
    y^2/4 ≤ (y-3*v)^2 := by
  have hb : y/2 ≤ y-3*v := by linarith
  nlinarith [mul_nonneg (sub_nonneg.mpr hb) (show 0 ≤ y-3*v+y/2 by linarith)]

theorem perturbation_ratio (n : ℝ) (hn : 0 ≤ n) :
    4*n*(n+1) ≤ (4*n+1)*(4*n+3) := by nlinarith [sq_nonneg n]

end MathOS.UnboundedQuartic

#print axioms MathOS.UnboundedQuartic.wick_lower
#print axioms MathOS.UnboundedQuartic.hessian_budget
#print axioms MathOS.UnboundedQuartic.influence_budget
#print axioms MathOS.UnboundedQuartic.weighted_comparison
#print axioms MathOS.UnboundedQuartic.large_field
#print axioms MathOS.UnboundedQuartic.perturbation_ratio
