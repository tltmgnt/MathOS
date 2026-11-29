import Mathlib

namespace MathOS.NSStrategy

/-- Halving the smoothing bound while quartering time preserves admissibility. -/
theorem shrink_smoothing (H T nu : ℝ) (h : 36*T ≤ H^2*nu) :
    36*(T/4) ≤ (H/2)^2*nu := by
  nlinarith

/-- The selected global radius satisfies the invariant ball inequality. -/
theorem global_radius_image (M nu : ℝ) (hn : 0 < nu)
    (hm : 0 ≤ M) (hsmall : M < nu/72) :
    M + (18/nu)*(nu/72+M)^2 ≤ nu/72+M := by
  have h₁ : 0 ≤ nu/72+M := by linarith
  have h₂ : 0 ≤ nu/36-(nu/72+M) := by linarith
  have h₃ : (nu/72+M)^2 ≤ (nu/36)^2 := by
    nlinarith [mul_nonneg h₂ (show 0 ≤ nu/36+(nu/72+M) by linarith)]
  have h₄ : (18/nu)*(nu/72+M)^2 ≤ (18/nu)*(nu/36)^2 :=
    mul_le_mul_of_nonneg_left h₃ (by positivity)
  have h₅ : (18/nu)*(nu/36)^2 = nu/72 := by
    field_simp [ne_of_gt hn] <;> ring
  linarith

/-- Strict smallness yields a strict contraction at the selected radius. -/
theorem global_radius_contraction (M nu : ℝ) (hn : 0 < nu)
    (hsmall : M < nu/72) :
    2*(18/nu)*(nu/72+M) < 1 := by
  have h : 36*(nu/72+M) < nu := by linarith
  have he : 2*(18/nu)*(nu/72+M) = (36*(nu/72+M))/nu := by
    ring
  rw [he]
  exact (div_lt_iff₀ hn).2 (by simpa using h)

/-- An admitted positive slab advances the covered time. -/
theorem prefix_progress (t T : ℝ) (h : 0 < T) : t < t+T := by
  linarith

/-- A smaller nominal time cannot overshoot a remaining positive horizon. -/
theorem no_overshoot (t T H : ℝ) (h : T ≤ H-t) : t+T ≤ H := by
  linarith

end MathOS.NSStrategy

#print axioms MathOS.NSStrategy.shrink_smoothing
#print axioms MathOS.NSStrategy.global_radius_image
#print axioms MathOS.NSStrategy.global_radius_contraction
#print axioms MathOS.NSStrategy.prefix_progress
#print axioms MathOS.NSStrategy.no_overshoot
