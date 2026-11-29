import Mathlib

namespace MathOS.SpatialContinuumScaling

theorem reciprocal_difference (x y : ℚ) (hx : x ≠ 0) (hy : y ≠ 0) :
    1/x-1/y=(y-x)/(x*y) := by
  field_simp [hx, hy] <;> ring

theorem coupling_square_bound (x y : ℝ) (hy : 0 ≤ y) (h : y ≤ x) :
    (x-y)^2 ≤ x^2-y^2 := by
  nlinarith [mul_nonneg hy (sub_nonneg.mpr h)]

theorem fourth_order_symbol (p q : ℝ) :
    p^4+q^4 ≤ (p^2+q^2)^2 := by
  nlinarith [mul_nonneg (sq_nonneg p) (sq_nonneg q)]

theorem positive_stencil (d a c : ℝ) (hc : 0 ≤ c) :
    d ≤ d+c*a^2*d^2 := by
  linarith [mul_nonneg (mul_nonneg hc (sq_nonneg a)) (sq_nonneg d)]

theorem transfer_root_identity (x s : ℝ) (h : s^2=1+x^2) :
    (s-x)*(s+x)=1 := by nlinarith

theorem physical_scaling_exclusion (r a b : ℝ) (ha : 0 < a) (h : a*b < 1-r) :
    b < (1-r)/a := by
  apply (lt_div_iff₀ ha).2
  simpa [mul_comm] using h

end MathOS.SpatialContinuumScaling

#print axioms MathOS.SpatialContinuumScaling.reciprocal_difference
#print axioms MathOS.SpatialContinuumScaling.coupling_square_bound
#print axioms MathOS.SpatialContinuumScaling.fourth_order_symbol
#print axioms MathOS.SpatialContinuumScaling.positive_stencil
#print axioms MathOS.SpatialContinuumScaling.transfer_root_identity
#print axioms MathOS.SpatialContinuumScaling.physical_scaling_exclusion
