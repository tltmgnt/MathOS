import Mathlib

namespace MathOS.InfiniteVolumeCluster

theorem resolvent_ratio (u : ℝ) (hu : 0 < u) :
    4/(u+4) < 1 := by
  apply (div_lt_iff₀ (by linarith : 0 < u+4)).2
  linarith

theorem geometric_step (q : ℚ) (n : ℕ) :
    q^n - q^(n+1) = (1-q)*q^n := by
  rw [pow_succ]
  ring

theorem even_cycle_partition (r : ℚ) :
    1+r^4 = (1-r^4)+2*r^4 := by ring

theorem conditional_influence (r x : ℝ) (hr : 0 ≤ r) (hx : 0 ≤ x) :
    r*(1-x^2) ≤ r*(1-r^2*x^2) + r^3*x^2 := by
  nlinarith [mul_nonneg hr (sq_nonneg x)]

theorem positive_bond_form (r x y : ℝ) (hr : 0 ≤ r) :
    0 ≤ (x+y)^2+r*(x-y)^2 :=
  add_nonneg (sq_nonneg _) (mul_nonneg hr (sq_nonneg _))

theorem pressure_boundary (r : ℝ) (hr : 0 ≤ r) (h : r < 1) :
    0 ≤ r/(1-r) :=
  div_nonneg hr (by linarith)

end MathOS.InfiniteVolumeCluster

#print axioms MathOS.InfiniteVolumeCluster.resolvent_ratio
#print axioms MathOS.InfiniteVolumeCluster.geometric_step
#print axioms MathOS.InfiniteVolumeCluster.even_cycle_partition
#print axioms MathOS.InfiniteVolumeCluster.conditional_influence
#print axioms MathOS.InfiniteVolumeCluster.positive_bond_form
#print axioms MathOS.InfiniteVolumeCluster.pressure_boundary
