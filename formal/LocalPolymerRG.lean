import Mathlib

namespace MathOS.LocalPolymerRG

theorem rank_one_positive (v x : ℝ) (hv : 0 ≤ v) :
    0 ≤ v*x^2 := mul_nonneg hv (sq_nonneg x)

theorem kp_budget (d r a : ℝ) (h : 0 < 1-d*r)
    (hb : a*(1-d*r) ≥ r) : r/(1-d*r) ≤ a := by
  exact (div_le_iff₀ h).2 hb

theorem weighted_tail (x w b : ℝ) (hw : 0 < w)
    (h : x*w ≤ b) : x ≤ b/w := by
  exact (le_div_iff₀ hw).2 h

theorem interval_widening (x l u e : ℝ)
    (hl : l ≤ x) (hu : x ≤ u) (he : 0 ≤ e) :
    l-e ≤ x ∧ x ≤ u+e := by constructor <;> linarith

theorem path_gauge_telescope {G : Type*} [Group G] (a b c u v : G) :
    (a*u*b⁻¹)*(b*v*c⁻¹) = a*(u*v)*c⁻¹ := by group

theorem loop_conjugation {G : Type*} [Group G] (a u : G) :
    a⁻¹*(a*u*a⁻¹)*a = u := by group

end MathOS.LocalPolymerRG

#print axioms MathOS.LocalPolymerRG.rank_one_positive
#print axioms MathOS.LocalPolymerRG.kp_budget
#print axioms MathOS.LocalPolymerRG.weighted_tail
#print axioms MathOS.LocalPolymerRG.interval_widening
#print axioms MathOS.LocalPolymerRG.path_gauge_telescope
#print axioms MathOS.LocalPolymerRG.loop_conjugation
