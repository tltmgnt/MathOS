import Mathlib

namespace MathOS.DerivedMotives

/-- The off-diagonal part of the square of a cone differential. -/
theorem cone_cancellation (a b f g : ℚ) (h : b*f=g*a) :
    b*f-g*a=0 := sub_eq_zero.mpr h

/-- A pair of anticommuting mixed terms cancels. -/
theorem tensor_cancellation (a b : ℚ) :
    a*b+(-b)*a=0 := by ring

/-- Rank arithmetic for the cohomology of a page. -/
theorem page_budget (n outgoing incoming : ℕ)
    (h : outgoing+incoming≤n) :
    n-outgoing-incoming+outgoing+incoming=n := by omega

/-- An idempotent has complementary idempotent. -/
theorem complementary_projector {R : Type*} [Ring R] (e : R)
    (h : e*e=e) : (1-e)*(1-e)=1-e := by
  rw [sub_mul, one_mul, mul_sub, mul_one, h, sub_self, sub_zero]

/-- The two summands associated with an idempotent are orthogonal. -/
theorem projector_orthogonality {R : Type*} [Ring R] (e : R)
    (h : e*e=e) : e*(1-e)=0 := by rw [mul_sub, mul_one, h, sub_self]

end MathOS.DerivedMotives

#print axioms MathOS.DerivedMotives.cone_cancellation
#print axioms MathOS.DerivedMotives.tensor_cancellation
#print axioms MathOS.DerivedMotives.page_budget
#print axioms MathOS.DerivedMotives.complementary_projector
#print axioms MathOS.DerivedMotives.projector_orthogonality
