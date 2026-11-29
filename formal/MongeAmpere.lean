import Mathlib

namespace MathOS.MongeAmpere

theorem determinant_linearization (a b c d x y z w t : ℚ) :
    (a+t*x)*(d+t*w)-(b+t*y)*(c+t*z)
      = a*d-b*c+t*(x*d+a*w-y*c-b*z)+t^2*(x*w-y*z) := by ring

theorem rank_one_det (a b x y t : ℚ) :
    (a+t*x^2)*(b+t*y^2)-(t*x*y)^2
      = a*b+t*(b*x^2+a*y^2) := by ring

theorem positive_path (b t : ℝ) (hb : |b|<1)
    (ht : 0≤t) (ht' : t≤1) : 0<1+t*b := by
  have h := abs_lt.mp hb
  by_cases hz : t=0
  · simp [hz]
  · have hp : 0<t*(b+1) := mul_pos (lt_of_le_of_ne ht (Ne.symm hz)) (by linarith)
    nlinarith

theorem ricci_numerator (u c k : ℚ) :
    k^2*u^2*(1-c^2)+k^2*u*c*(1+u*c)
      = k^2*(u*c+u^2) := by ring

theorem uniqueness_energy (b g e : ℝ) (hb : 0<b)
    (hg : 0≤g) (h : b*g/4≤e) (he : e=0) : g=0 := by
  by_contra hn
  have hp := mul_pos hb (lt_of_le_of_ne hg (Ne.symm hn))
  linarith

theorem residual_squared (x y c : ℝ) (hx : 0≤x)
    (h : x^2≤c*x*y) : x^2≤c^2*y^2 := by
  by_cases hz : x=0
  · simp [hz, mul_nonneg (sq_nonneg c) (sq_nonneg y)]
  · have hp : 0<x := lt_of_le_of_ne hx (Ne.symm hz)
    have h₁ : x≤c*y := by
      apply le_of_not_gt
      intro hn
      have hh := mul_pos hp (sub_pos.mpr hn)
      nlinarith
    have h₂ : 0≤c*y := le_trans hx h₁
    nlinarith [mul_nonneg (sub_nonneg.mpr h₁) (add_nonneg h₂ hx)]

end MathOS.MongeAmpere

#print axioms MathOS.MongeAmpere.determinant_linearization
#print axioms MathOS.MongeAmpere.rank_one_det
#print axioms MathOS.MongeAmpere.positive_path
#print axioms MathOS.MongeAmpere.ricci_numerator
#print axioms MathOS.MongeAmpere.uniqueness_energy
#print axioms MathOS.MongeAmpere.residual_squared
