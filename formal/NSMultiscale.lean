import Mathlib

namespace MathOS.NSMultiscale

/-- Amplitude scaling cancels the inverse frequency weight. -/
theorem critical_weight (a k d : ℝ) (hk : k ≠ 0) (hd : d ≠ 0) :
    (d*a)/(d*k) = a/k := by
  field_simp [hk, hd] <;> ring

/-- Time compression cancels two powers in a quartic flux scaling. -/
theorem integrated_flux (a d : ℝ) (hd : d ≠ 0) :
    (d^4*a)/d^2 = d^2*a := by
  field_simp [hd] <;> ring

/-- The order-zero contraction factor is unchanged by rescaling. -/
theorem contraction_scaling (H V R d : ℝ) (hd : d ≠ 0) :
    2*(H/d)*(d*V+d*R) = 2*H*(V+R) := by
  field_simp [hd] <;> ring

/-- Reverse triangle plus nonincreasing energy excludes nonzero amplification. -/
theorem recurrence_gap (A B D L d : ℝ)
    (hA : L ≤ A) (hB : B ≤ A) (hD : d*A ≤ D+B)
    (hd : 1 ≤ d) :
    (d-1)*L ≤ D := by
  have h := mul_le_mul_of_nonneg_left hA (sub_nonneg.mpr hd)
  nlinarith

/-- An exact rational squared comparison verifies a positive norm lower bound. -/
theorem lower_norm (a e L : ℝ) (ha : 0 ≤ a) (he : 0 ≤ e)
    (hL : 0 ≤ L) (h : (L+e)^2 ≤ a^2) :
    L ≤ a-e := by
  by_contra! hn
  have hp : 0 < L+e-a := by linarith
  have hq : 0 < L+e+a := by linarith
  nlinarith [mul_pos hp hq]

end MathOS.NSMultiscale

#print axioms MathOS.NSMultiscale.critical_weight
#print axioms MathOS.NSMultiscale.integrated_flux
#print axioms MathOS.NSMultiscale.contraction_scaling
#print axioms MathOS.NSMultiscale.recurrence_gap
#print axioms MathOS.NSMultiscale.lower_norm
