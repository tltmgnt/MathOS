import Mathlib

namespace MathOS.GaugeCompactness

theorem transverse_identity (a b x y : ℝ) :
    (x^2+y^2)*(a^2+b^2)-(x*a+y*b)^2=(x*b-y*a)^2 := by ring

theorem tail_budget (k n e : ℝ) (hk : n^2≤k)
    (he : 0≤e) : n^2*e≤k*e :=
  mul_le_mul_of_nonneg_right hk he

theorem difference_budget (a b : ℝ) :
    (a-b)^2≤2*a^2+2*b^2 := by
  nlinarith [sq_nonneg (a+b)]

theorem reflection_norm (a b q : ℝ) :
    (a-2*b*q)^2=a^2-4*a*b*q+4*b^2*q^2 := by ring

theorem gauge_radial_factor (r p : ℚ) (hr : r≠0) (hd : r+p≠0) :
    2/(r+p)-2/r = -2*p/(r*(r+p)) := by
  field_simp [hr, hd]
  ring

theorem radial_derivative_bound (r p : ℝ) (hr : 0≤r) (hp : 0≤p) :
    r*(2*r+p)≤2*(r+p)^2 := by
  nlinarith [mul_nonneg hr hp, sq_nonneg p]

end MathOS.GaugeCompactness

#print axioms MathOS.GaugeCompactness.transverse_identity
#print axioms MathOS.GaugeCompactness.tail_budget
#print axioms MathOS.GaugeCompactness.difference_budget
#print axioms MathOS.GaugeCompactness.reflection_norm
#print axioms MathOS.GaugeCompactness.gauge_radial_factor
#print axioms MathOS.GaugeCompactness.radial_derivative_bound
