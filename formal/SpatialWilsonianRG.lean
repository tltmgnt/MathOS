import Mathlib

namespace MathOS.SpatialWilsonianRG

theorem edge_energy_nonnegative (v x y : ℝ) (hv : 0 ≤ v) :
    0 ≤ v*(x+y)^2 := mul_nonneg hv (sq_nonneg _)

theorem shell_energy_add (s t : ℝ) :
    Real.exp (-(s+t)/2) = Real.exp (-s/2)*Real.exp (-t/2) := by
  rw [show -(s+t)/2 = -s/2 + -t/2 by ring, Real.exp_add]

theorem support_contraction (d k : ℝ) (hd : 0 ≤ d) (hk : 1 ≤ k) :
    Real.exp (-d*k/2) ≤ Real.exp (-d/2) := by
  apply Real.exp_le_exp.mpr
  have h := mul_nonneg hd (sub_nonneg.mpr hk)
  nlinarith

theorem mass_budget (e r A B u E Z : ℝ)
    (he : e ≤ E) (hr : r ≤ Z) (hA : 0 ≤ A) (hB : 0 ≤ B)
    (h : A*E+B*Z+u ≤ E) : A*e+B*r+u ≤ E := by
  have h1 := mul_le_mul_of_nonneg_left he hA
  have h2 := mul_le_mul_of_nonneg_left hr hB
  linarith

theorem irrelevant_budget (e r q K v E Z : ℝ)
    (he0 : 0 ≤ e) (hr0 : 0 ≤ r) (he : e ≤ E) (hr : r ≤ Z)
    (hq : 0 ≤ q) (hK : 0 ≤ K)
    (h : q*Z+K*(E+Z)^2+v ≤ Z) : q*r+K*(e+r)^2+v ≤ Z := by
  have h1 := mul_le_mul_of_nonneg_left hr hq
  have hs : (e+r)^2 ≤ (E+Z)^2 := by
    have hsum : 0 ≤ E+Z-(e+r) := by linarith
    have hplus : 0 ≤ E+Z+(e+r) := by linarith
    nlinarith [mul_nonneg hsum hplus]
  have h2 := mul_le_mul_of_nonneg_left hs hK
  linarith

theorem midpoint_error (lo hi c : ℝ) (hlo : lo ≤ c) (hhi : c ≤ hi) :
    |c-(lo+hi)/2| ≤ (hi-lo)/2 := by
  apply abs_le.mpr
  constructor <;> linarith

end MathOS.SpatialWilsonianRG

#print axioms MathOS.SpatialWilsonianRG.edge_energy_nonnegative
#print axioms MathOS.SpatialWilsonianRG.shell_energy_add
#print axioms MathOS.SpatialWilsonianRG.support_contraction
#print axioms MathOS.SpatialWilsonianRG.mass_budget
#print axioms MathOS.SpatialWilsonianRG.irrelevant_budget
#print axioms MathOS.SpatialWilsonianRG.midpoint_error
