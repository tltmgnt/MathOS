import Mathlib

namespace MathOS.QuantumGaugeRenormalization

theorem cube_partition_positive (r : ℚ) : 0 < 1+r^6 := by
  have h : 0 ≤ r^6 := by positivity
  linarith

theorem character_marginal (r : ℚ) :
    (1+r)/2+(1-r)/2=1 := by ring

theorem cube_covariance_numerator (r : ℚ) :
    (r^2+r^4)*(1+r^6)-(r+r^5)^2=r^4*(1-r^2)^2 := by ring

theorem contraction_nonnegative (a b : ℝ) (hb : 0<b)
    (h : a≤b) : 0≤1-a/b := by
  have h' : a/b≤1 := (div_le_iff₀ hb).2 (by linarith)
  linarith

theorem reflection_square (a b c : ℚ) (h : 0≤c) :
    0≤c*(a+b)^2 := mul_nonneg h (sq_nonneg _)

theorem two_step_error (a b : ℝ) (hb : b≤1)
    (hab : a≤b) : b^2-a^2≤2*(b-a) := by
  have h₁ : 0≤b-a := sub_nonneg.mpr hab
  have h₂ : 0≤2-(a+b) := by linarith
  nlinarith [mul_nonneg h₁ h₂]

end MathOS.QuantumGaugeRenormalization

#print axioms MathOS.QuantumGaugeRenormalization.cube_partition_positive
#print axioms MathOS.QuantumGaugeRenormalization.character_marginal
#print axioms MathOS.QuantumGaugeRenormalization.cube_covariance_numerator
#print axioms MathOS.QuantumGaugeRenormalization.contraction_nonnegative
#print axioms MathOS.QuantumGaugeRenormalization.reflection_square
#print axioms MathOS.QuantumGaugeRenormalization.two_step_error
