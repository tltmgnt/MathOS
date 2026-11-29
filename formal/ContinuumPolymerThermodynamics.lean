import Mathlib

namespace MathOS.ContinuumPolymerThermodynamics

theorem marked_budget (a b z : ℝ) (ha : a ≤ b/2) (hz : z ≤ b/8) :
    a+4*z ≤ b := by linarith

theorem anchored_ratio (d : ℝ) (hd : 0 ≤ d) :
    d^2 ≤ (d+1)^2 := by nlinarith

theorem weighted_kp_budget (d s : ℝ) (hd : 0 ≤ d) (hs : 0 ≤ s)
    (h : (d+1)*s ≤ 1) : d*s ≤ 1 := by
  nlinarith

theorem small_exponent (u v k : ℝ) (hu : 0 ≤ u) (hv : v ≤ u)
    (hk : 1 ≤ k) : v ≤ u*k := by
  nlinarith [mul_nonneg hu (show 0 ≤ k-1 by linarith)]

theorem difference_product (a b x y : ℝ) :
    a*b-x*y=(a-x)*b+x*(b-y) := by ring

theorem boundary_factor (s z e : ℝ) (hz : 0 < z) (h : 2*s ≤ z*e) :
    2*s/z ≤ e := by
  apply (div_le_iff₀ hz).2
  simpa [mul_comm] using h

end MathOS.ContinuumPolymerThermodynamics

#print axioms MathOS.ContinuumPolymerThermodynamics.marked_budget
#print axioms MathOS.ContinuumPolymerThermodynamics.anchored_ratio
#print axioms MathOS.ContinuumPolymerThermodynamics.weighted_kp_budget
#print axioms MathOS.ContinuumPolymerThermodynamics.small_exponent
#print axioms MathOS.ContinuumPolymerThermodynamics.difference_product
#print axioms MathOS.ContinuumPolymerThermodynamics.boundary_factor
