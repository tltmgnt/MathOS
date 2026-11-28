import Mathlib

namespace MathOS.NSContinuation

/-- Propagate uncertainty from the actual initial state to the next center. -/
theorem robust_defect {X : Type*} [MetricSpace X]
    (a b c : X) (I E : ℝ) (hi : dist a b ≤ I) (he : dist b c ≤ E) :
    dist a c ≤ I+E :=
  (dist_triangle a b c).trans (add_le_add hi he)

/-- Residual-based error for a contraction. -/
theorem error_bound (e D q : ℝ) (hq : q < 1)
    (h : e ≤ D+q*e) : e ≤ D/(1-q) := by
  apply (le_div_iff₀ (sub_pos.mpr hq)).2
  nlinarith

/-- A small-data ball stays invariant under the scalar majorant. -/
theorem global_ball (M K B x : ℝ) (hK : 0 ≤ K)
    (hx : 0 ≤ x) (hB : x ≤ B) (h : M+K*B^2 ≤ B) :
    M+K*x^2 ≤ B := by
  have hs : x^2 ≤ B^2 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr hB) (show 0 ≤ B+x by linarith)]
  have hm := mul_le_mul_of_nonneg_left hs hK
  exact (add_le_add_left hm M).trans h

/-- A decaying norm majorant also bounds the squared norm. -/
theorem squared_energy_bound (x B d : ℝ) (hx : 0 ≤ x)
    (h : x ≤ B*d) : x^2/2 ≤ B^2*d^2/2 := by
  have hh := mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ B*d+x by linarith)
  nlinarith

/-- Defect-aware enstrophy bookkeeping. -/
theorem enstrophy_balance (start finish diss stretch defect : ℝ)
    (h : finish-start+diss-stretch=defect) :
    finish+diss=start+stretch+defect := by linarith

end MathOS.NSContinuation

#print axioms MathOS.NSContinuation.robust_defect
#print axioms MathOS.NSContinuation.error_bound
#print axioms MathOS.NSContinuation.global_ball
#print axioms MathOS.NSContinuation.squared_energy_bound
#print axioms MathOS.NSContinuation.enstrophy_balance
