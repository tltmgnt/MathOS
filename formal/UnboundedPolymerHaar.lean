import Mathlib

namespace MathOS.UnboundedPolymerHaar

theorem shifted_quartic_nonnegative (x v : ℝ) :
    0 ≤ (x^2-3*v)^2 := sq_nonneg _

theorem shifted_quartic_majorant (x v : ℝ) :
    (x^2-3*v)^2 ≤ 2*x^4+18*v^2 := by
  nlinarith [sq_nonneg (x^2+3*v)]

theorem marked_activity_budget (e d : ℝ) (he : 0 ≤ e)
    (hd : d ≤ 1) : e*d ≤ e := by
  nlinarith [mul_nonneg he (sub_nonneg.mpr hd)]

theorem haar_cross_term (a b c : ℝ) :
    ((a^2+b^2+2*a*b*c)-(a^2+b^2))/8=a*b*c/4 := by ring

theorem connected_remainder (e f g A B C : ℝ)
    (he : -A ≤ e) (he' : e ≤ 0)
    (hf : -B ≤ f) (hf' : f ≤ 0)
    (hg : -C ≤ g) (hg' : g ≤ 0) :
    -A ≤ e-f-g ∧ e-f-g ≤ B+C := by constructor <;> linarith

theorem local_weighted_bound (x y a b : ℝ)
    (hx : |x| ≤ a) (hy : |y| ≤ b) :
    |x*y| ≤ a*b := by
  rw [abs_mul]
  exact mul_le_mul hx hy (abs_nonneg _) (le_trans (abs_nonneg _) hx)

end MathOS.UnboundedPolymerHaar

#print axioms MathOS.UnboundedPolymerHaar.shifted_quartic_nonnegative
#print axioms MathOS.UnboundedPolymerHaar.shifted_quartic_majorant
#print axioms MathOS.UnboundedPolymerHaar.marked_activity_budget
#print axioms MathOS.UnboundedPolymerHaar.haar_cross_term
#print axioms MathOS.UnboundedPolymerHaar.connected_remainder
#print axioms MathOS.UnboundedPolymerHaar.local_weighted_bound
