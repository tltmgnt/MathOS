import Mathlib

namespace MathOS.NSConcentration

/-- Split a nonlinear estimate using a tunable positive parameter. -/
theorem split_square (l h θ : ℝ) (ht : 0 < θ) :
    (l+h)^2 ≤ (1+1/θ)*l^2+(1+θ)*h^2 := by
  have hs : 0 ≤ (l-θ*h)^2 / θ :=
    div_nonneg (sq_nonneg _) ht.le
  have he : (l-θ*h)^2 / θ =
      (1+1/θ)*l^2+(1+θ)*h^2-(l+h)^2 := by
    field_simp [ne_of_gt ht] <;> ring
  rw [he] at hs
  linarith

/-- A bounded high tail absorbs the high-frequency nonlinear term. -/
theorem high_tail_absorption (nu θ η a b : ℝ)
    (ht : 0 ≤ θ) (ha : a ≤ η) (hb : 0 ≤ b) :
    3*(1+θ)*a*b - nu*b/3 ≤ -(nu/3-3*(1+θ)*η)*b := by
  have hc : 0 ≤ 3*(1+θ)*b := by positivity
  have hm := mul_le_mul_of_nonneg_left ha hc
  nlinarith

/-- A positive dissipation margin bounds accumulated dissipation. -/
theorem integrated_dissipation (a b δ M F T : ℝ)
    (ha : 0 ≤ a) (hd : 0 < δ) (h : a+δ*b ≤ M+F*T) :
    b ≤ (M+F*T)/δ := by
  apply (le_div_iff₀ hd).2
  nlinarith

/-- Positive high-mode weights convert a stronger norm into a tail bound. -/
theorem tail_error (a b w : ℝ) (hw : 0 < w) (h : w*a ≤ b) :
    a ≤ b/w := by
  apply (le_div_iff₀ hw).2
  simpa [mul_comm] using h

end MathOS.NSConcentration

#print axioms MathOS.NSConcentration.split_square
#print axioms MathOS.NSConcentration.high_tail_absorption
#print axioms MathOS.NSConcentration.integrated_dissipation
#print axioms MathOS.NSConcentration.tail_error
