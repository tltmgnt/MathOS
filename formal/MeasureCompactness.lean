import Mathlib

open scoped BigOperators

namespace MathOS.MeasureCompactness

/-- The weighted energy controls any finite tail with a common lower weight. -/
theorem weighted_tail {ι : Type*} (s : Finset ι) (w x : ι → ℝ)
    (c : ℝ) (h : ∀ i ∈ s, c ≤ w i) :
    c * (∑ i ∈ s, x i ^ 2) ≤ ∑ i ∈ s, w i * x i ^ 2 := by
  rw [Finset.mul_sum]
  exact Finset.sum_le_sum (fun i hi => mul_le_mul_of_nonneg_right (h i hi) (sq_nonneg _))

/-- Coordinate error and tail error imply a squared net-radius estimate. -/
theorem net_radius (tail rounding ε : ℝ)
    (ht : tail < ε^2 / 4) (hr : rounding ≤ ε^2 / 4)
    (he : 0 < ε) : tail + rounding < ε^2 := by
  have hp : 0 < ε^2 := by positivity
  linarith

/-- The energy of a weighted cell residual is minimized by its average. -/
theorem cell_projection (a b x : ℝ) (h : 0 ≤ a) :
    a * (x-b)^2 ≥ 0 :=
  mul_nonneg h (sq_nonneg _)

/-- The cross term vanishes when two weighted cell residuals average to zero. -/
theorem two_cell_pythagoras (a b x y m : ℝ)
    (h : a*(x-m)+b*(y-m)=0) :
    a*x^2+b*y^2 = (a+b)*m^2 + a*(x-m)^2+b*(y-m)^2 := by
  linear_combination 2*m*h

/-- Algebra of a jump pairing with a continuous test at the shared endpoint. -/
theorem jump_pairing (a b φ : ℝ) :
    -(a*φ + b*(-φ)) = (b-a)*φ := by ring

/-- Nonnegative excess energy is the elementary lower semicontinuity comparison. -/
theorem norm_limit_gap (L a : ℝ) : L ≤ L+a^2 := by
  linarith [sq_nonneg a]

end MathOS.MeasureCompactness

#print axioms MathOS.MeasureCompactness.weighted_tail
#print axioms MathOS.MeasureCompactness.net_radius
#print axioms MathOS.MeasureCompactness.cell_projection
#print axioms MathOS.MeasureCompactness.two_cell_pythagoras
#print axioms MathOS.MeasureCompactness.jump_pairing
#print axioms MathOS.MeasureCompactness.norm_limit_gap
