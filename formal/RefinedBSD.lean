import Mathlib

namespace MathOS.RefinedBSD

theorem duplication_numerator (x z d : ℚ) :
    (x^2+d^2*z^2)^2=x^4+2*d^2*x^2*z^2+d^4*z^4 := by ring

theorem height_step (a b e : ℝ) (h : |b-4*a|≤e) :
    |b/4-a|≤e/4 := by
  have hh := abs_le.mp h
  apply abs_le.mpr
  constructor <;> linarith [hh.1,hh.2]

theorem height_polarization (p q c : ℝ) :
    ((p+q+2*c)-p-q)/2=c := by ring

theorem index_square (h m : ℝ) (hm : 2≤m) (hh : 0≤h) :
    4*h≤m^2*h := by
  have h₁ : 0≤m-2 := by linarith
  have h₂ : 0≤m+2 := by linarith
  have h₃ : 4≤m^2 := by nlinarith [mul_nonneg h₁ h₂]
  exact mul_le_mul_of_nonneg_right h₃ hh

theorem agm_order (a b : ℝ) (ha : 0≤a) (hb : 0≤b) :
    Real.sqrt (a*b)≤(a+b)/2 := by
  have hs := Real.sq_sqrt (mul_nonneg ha hb)
  have hn := Real.sqrt_nonneg (a*b)
  nlinarith [sq_nonneg (a-b)]

theorem quotient_identity (l o r c t : ℚ) (ho : o≠0) (hr : r≠0)
    (hc : c≠0) : (l*t^2/(o*r*c))*(o*r*c)=l*t^2 := by
  field_simp

end MathOS.RefinedBSD

#print axioms MathOS.RefinedBSD.duplication_numerator
#print axioms MathOS.RefinedBSD.height_step
#print axioms MathOS.RefinedBSD.height_polarization
#print axioms MathOS.RefinedBSD.index_square
#print axioms MathOS.RefinedBSD.agm_order
#print axioms MathOS.RefinedBSD.quotient_identity
