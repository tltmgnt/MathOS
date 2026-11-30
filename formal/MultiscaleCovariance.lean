import Mathlib

namespace MathOS.MultiscaleCovariance

theorem weighted_mass (u a : ℝ) (h : 8*a^2 ≤ u/2) :
    u/2 ≤ u-8*a^2 := by linarith

theorem geometric_budget (q : ℚ) (hq : q ≤ 1/2) :
    1/2 ≤ 1-q := by linarith

theorem tree_difference (a b c d : ℝ) :
    a*b-c*d=(a-c)*b+c*(b-d) := by ring

theorem positive_interpolation (a b t : ℝ) (ha : 0≤a) (hb : 0≤b)
    (ht : 0≤t) (h : t≤1) : 0≤t*a+(1-t)*b := by
  exact add_nonneg (mul_nonneg ht ha) (mul_nonneg (sub_nonneg.mpr h) hb)

theorem cap_exclusion (l a b : ℝ) (h : a≤b) (hl : b<l) :
    ¬ l≤a := by linarith

theorem radius_power (r : ℝ) :
    (r^2)^4=r^8 := by ring

end MathOS.MultiscaleCovariance

#print axioms MathOS.MultiscaleCovariance.weighted_mass
#print axioms MathOS.MultiscaleCovariance.geometric_budget
#print axioms MathOS.MultiscaleCovariance.tree_difference
#print axioms MathOS.MultiscaleCovariance.positive_interpolation
#print axioms MathOS.MultiscaleCovariance.cap_exclusion
#print axioms MathOS.MultiscaleCovariance.radius_power
