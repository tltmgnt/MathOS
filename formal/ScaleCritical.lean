import Mathlib

namespace MathOS.ScaleCritical

/-- Fourier l1 and Euclidean weights in dimension three. -/
theorem frequency_weight (a b c : ℝ) :
    (a+b+c)^2 ≤ 3*(a^2+b^2+c^2) := by
  nlinarith [sq_nonneg (a-b), sq_nonneg (b-c), sq_nonneg (a-c)]

/-- The time-space norm controls the product of its two summands. -/
theorem critical_budget (a b : ℝ) : 4*a*b ≤ (a+b)^2 := by
  nlinarith [sq_nonneg (a-b)]

/-- A bilinear majorant gives an invariant ball. -/
theorem critical_ball (M K R x : ℝ) (hK : 0 ≤ K)
    (hx : 0 ≤ x) (hR : x ≤ R) (h : 2*M+K*R^2 ≤ R) :
    2*M+K*x^2 ≤ R := by
  have hs : x^2 ≤ R^2 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr hR) (show 0 ≤ R+x by linarith)]
  exact (add_le_add_left (mul_le_mul_of_nonneg_left hs hK) (2*M)).trans h

/-- Shell-localized energy retains both transfer and defect. -/
theorem shell_balance (start finish diss transfer work : ℝ)
    (h : finish-start+diss+transfer=work) :
    finish+diss=start-transfer+work := by linarith

/-- The weight inequality underlying a dyadic fractional norm. -/
theorem shell_weight (w q : ℝ)
    (hlo : w ≤ q) (hhi : q ≤ 4*w) (E : ℝ) (hE : 0 ≤ E) :
    w*E ≤ q*E ∧ q*E ≤ 4*w*E := by
  constructor
  · exact mul_le_mul_of_nonneg_right hlo hE
  · exact mul_le_mul_of_nonneg_right hhi hE

/-- Critical tail estimates retain the cutoff weight. -/
theorem tail_weight (a b E : ℝ) (h : a ≤ b) (hE : 0 ≤ E) :
    a*E ≤ b*E := mul_le_mul_of_nonneg_right h hE

/-- The symbol difference distributes across a bilinear term. -/
theorem commutator_symbol {R : Type*} [Ring R] (p q z : R) :
    p*z-q*z=(p-q)*z := by noncomm_ring

end MathOS.ScaleCritical

#print axioms MathOS.ScaleCritical.frequency_weight
#print axioms MathOS.ScaleCritical.critical_budget
#print axioms MathOS.ScaleCritical.critical_ball
#print axioms MathOS.ScaleCritical.shell_balance
#print axioms MathOS.ScaleCritical.shell_weight
#print axioms MathOS.ScaleCritical.tail_weight
#print axioms MathOS.ScaleCritical.commutator_symbol
