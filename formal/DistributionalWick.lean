import Mathlib

namespace MathOS.DistributionalWick

theorem wick_lower (x v : ℝ) :
    -6*v^2 ≤ x^4-6*v*x^2+3*v^2 := by
  nlinarith [sq_nonneg (x^2-3*v)]

theorem wick_shift (x v : ℝ) :
    x^4-6*v*x^2+3*v^2+6*v^2=(x^2-3*v)^2 := by ring

theorem shell_denominator (x y r : ℝ) (hx : x^2≤r^2) (hy : y^2≤r^2) :
    x^2+y^2≤2*r^2 := by linarith

theorem geometric_ratio : (2/3 : ℚ)^3 ≤ (5/6)^4 := by norm_num

theorem square_root_ratio : (5/6 : ℚ) ≤ (11/12)^2 := by norm_num

theorem negative_tail_threshold (a b : ℝ) (ht : a < -2*b) :
    a+b < -b := by linarith

end MathOS.DistributionalWick

#print axioms MathOS.DistributionalWick.wick_lower
#print axioms MathOS.DistributionalWick.wick_shift
#print axioms MathOS.DistributionalWick.shell_denominator
#print axioms MathOS.DistributionalWick.geometric_ratio
#print axioms MathOS.DistributionalWick.square_root_ratio
#print axioms MathOS.DistributionalWick.negative_tail_threshold
