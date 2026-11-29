import Mathlib

namespace MathOS.NSPartialRegularity

/-- An outward squared bound gives a safe nonnegative root bound. -/
theorem root_bound (x b : ℝ) (hx : 0 ≤ x) (hb : 0 ≤ b)
    (h : x^2 ≤ b^2) : x ≤ b := by
  by_contra! hn
  nlinarith [mul_pos (sub_pos.mpr hn) (show 0 < x+b by linarith)]

/-- The cubic comparison used for a velocity plus an error. -/
theorem cubic_comparison (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    (a+b)^3 ≤ 4*(a^3+b^3) := by
  nlinarith [mul_nonneg (add_nonneg ha hb) (sq_nonneg (a-b))]

/-- A rational dissipation budget bounds the number of disjoint cells. -/
theorem cell_count (n e nu r E : ℝ)
    (he : 0 < e) (hn : 0 < nu) (hr : 0 < r)
    (h : n*(e*nu*r) ≤ E) : n ≤ E/(e*nu*r) :=
  (le_div_iff₀ (by positivity)).2 h

/-- The dimensionless dissipation is invariant under Euclidean scaling. -/
theorem dissipation_scaling (E nu r d : ℝ)
    (hn : nu ≠ 0) (hr : r ≠ 0) (hd : d ≠ 0) :
    (E/d)/(nu*(r/d)) = E/(nu*r) := by
  field_simp [hn, hr, hd] <;> ring

/-- A strict verified upper bound below a supplied threshold transfers. -/
theorem threshold_transfer (C D U V ε : ℝ)
    (hc : C ≤ U) (hd : D ≤ V) (h : U+V < ε) : C+D < ε :=
  (add_le_add hc hd).trans_lt h

end MathOS.NSPartialRegularity

#print axioms MathOS.NSPartialRegularity.root_bound
#print axioms MathOS.NSPartialRegularity.cubic_comparison
#print axioms MathOS.NSPartialRegularity.cell_count
#print axioms MathOS.NSPartialRegularity.dissipation_scaling
#print axioms MathOS.NSPartialRegularity.threshold_transfer
