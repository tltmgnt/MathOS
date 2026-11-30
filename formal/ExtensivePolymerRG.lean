import Mathlib

namespace MathOS.ExtensivePolymerRG

theorem neighborhood_budget (d eta k : ℝ) (hk : 0 ≤ k)
    (h : (d+1)*eta ≤ 1) : k*((d+1)*eta) ≤ k := by
  simpa using mul_le_mul_of_nonneg_left h hk

theorem chain_decimation (a b x z : ℝ) :
    ((1+a*x)*(1+b*z)+(1-a*x)*(1-b*z))/2 = 1+a*b*x*z := by ring

theorem chain_contraction (a b q : ℝ) (ha : |a| ≤ q) (hb : |b| ≤ q) :
    |a*b| ≤ q^2 := by
  rw [abs_mul, pow_two]
  exact mul_le_mul ha hb (abs_nonneg b) (le_trans (abs_nonneg a) ha)

theorem character_dimension_bound (a n : ℝ) (ha : 0 ≤ a) (hn : 1 ≤ n) :
    a/(n+1)^2 ≤ a/4 := by
  have h : 4 ≤ (n+1)^2 := by nlinarith [sq_nonneg (n-1)]
  have hp : 0 < (n+1)^2 := by linarith
  apply (div_le_iff₀ hp).2
  have hh := mul_le_mul_of_nonneg_left h (show 0 ≤ a/4 by positivity)
  nlinarith

theorem path_covariance {G : Type*} [Group G] (a b c u v : G) :
    (a*u*b⁻¹)*(b*v*c⁻¹) = a*(u*v)*c⁻¹ := by group

theorem regulator_exponent (m r R J d : ℝ) (hm : 0 ≤ m)
    (hr : 0 ≤ r) (hR : r ≤ R) :
    2*d*J-m*R^2/2 ≤ 2*d*J-m*r^2/2 := by
  have h : r^2 ≤ R^2 := by
    have hsum : 0 ≤ R+r := by linarith
    nlinarith [mul_nonneg (sub_nonneg.mpr hR) hsum]
  have hh := mul_le_mul_of_nonneg_left h hm
  linarith

end MathOS.ExtensivePolymerRG

#print axioms MathOS.ExtensivePolymerRG.neighborhood_budget
#print axioms MathOS.ExtensivePolymerRG.chain_decimation
#print axioms MathOS.ExtensivePolymerRG.chain_contraction
#print axioms MathOS.ExtensivePolymerRG.character_dimension_bound
#print axioms MathOS.ExtensivePolymerRG.path_covariance
#print axioms MathOS.ExtensivePolymerRG.regulator_exponent
