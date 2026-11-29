import Mathlib

namespace MathOS.LocalizedContinuumClusters

theorem quartic_lower (x v : ℝ) :
    -6*v^2 ≤ x^4-6*v*x^2+3*v^2 := by
  nlinarith [sq_nonneg (x^2-3*v)]

theorem threshold_growth (a k : ℝ) (ha : 0 ≤ a) (hk : 1 ≤ k) :
    8*(k+1)+a ≤ (16+a)*k := by
  nlinarith [mul_nonneg ha (show 0 ≤ k-1 by linarith)]

theorem normalized_weight_difference (x y z w : ℝ) (hz : z ≠ 0) (hw : w ≠ 0) :
    x/z-y/w=(x-y)/z+y*(w-z)/(z*w) := by
  field_simp [hz, hw]
  ring

theorem product_difference (x y a b : ℝ) :
    x*y-a*b=(x-a)*y+a*(y-b) := by ring

theorem visibility (c m e s : ℝ) (h : c ≤ s+m*e) :
    c-m*e ≤ s := by linarith

theorem gap_exclusion (d b : ℝ) (h : b < d) :
    ¬ d ≤ b := by linarith

end MathOS.LocalizedContinuumClusters

#print axioms MathOS.LocalizedContinuumClusters.quartic_lower
#print axioms MathOS.LocalizedContinuumClusters.threshold_growth
#print axioms MathOS.LocalizedContinuumClusters.normalized_weight_difference
#print axioms MathOS.LocalizedContinuumClusters.product_difference
#print axioms MathOS.LocalizedContinuumClusters.visibility
#print axioms MathOS.LocalizedContinuumClusters.gap_exclusion
