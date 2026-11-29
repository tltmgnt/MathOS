import Mathlib

namespace MathOS.NonabelianCharacterNetworks

theorem positive_character_weight (a x : ℝ) (ha : 0 ≤ a)
    (h : 2*a < 1) (hx : -2 ≤ x) : 0 < 1+a*x := by
  have h' := mul_nonneg ha (show 0 ≤ x+2 by linarith)
  nlinarith

theorem cube_covariance_numerator (r : ℚ) :
    (r^2+r^4/16)*(1+r^6/16)-(r+r^5/16)^2
      = r^4*(1-r^2)^2/16 := by ring

theorem singlet_norm (p r : ℚ) (hp : p=1) (hr : r=1/2) :
    p-r+1/4=3/4 := by rw [hp,hr]; norm_num

theorem tail_lower (z e l : ℝ) (h : l ≤ z-e) (he : 0 ≤ e) :
    l ≤ z+e := by linarith

theorem positive_sandwich (d x : ℝ) (h : 0 ≤ d) :
    0 ≤ d*x^2 := mul_nonneg h (sq_nonneg x)

theorem spectral_weight (q : ℝ) (h : 0 ≤ q) (hq : q ≤ 1) :
    q^6 ≤ q^4 := by
  have h₂ : q*q ≤ 1 := by nlinarith [mul_nonneg h (sub_nonneg.mpr hq)]
  have h₄ : 0 ≤ q^4 := pow_nonneg h 4
  nlinarith [mul_nonneg h₄ (sub_nonneg.mpr h₂)]

end MathOS.NonabelianCharacterNetworks

#print axioms MathOS.NonabelianCharacterNetworks.positive_character_weight
#print axioms MathOS.NonabelianCharacterNetworks.cube_covariance_numerator
#print axioms MathOS.NonabelianCharacterNetworks.singlet_norm
#print axioms MathOS.NonabelianCharacterNetworks.tail_lower
#print axioms MathOS.NonabelianCharacterNetworks.positive_sandwich
#print axioms MathOS.NonabelianCharacterNetworks.spectral_weight
