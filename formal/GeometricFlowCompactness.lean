import Mathlib

namespace MathOS.GeometricFlowCompactness

theorem rosenau_identity (s c x y : ℝ) (hs : c^2-s^2=1)
    (hx : x^2-y^2=1) :
    c*(x+c)-s^2=1+c*x ∧ x*(x+c)-y^2=1+c*x := by
  constructor
  · nlinarith [hs]
  · nlinarith [hx]

theorem curvature_ratio_lower (x c : ℝ) (hx : 1≤x) (hc : 1≤c) :
    x+c≤1+c*x := by
  nlinarith [mul_nonneg (sub_nonneg.mpr hx) (sub_nonneg.mpr hc)]

theorem curvature_ratio_upper (x c : ℝ) (hc : 1≤c) :
    1+c*x≤c*(x+c) := by
  nlinarith [mul_nonneg (sub_nonneg.mpr hc) (show 0≤c+1 by linarith)]

theorem convex_step (u v a : ℝ) (h : u≤v) (ha : 0≤a) (hb : a≤1) :
    u≤(1-a)*u+a*v ∧ (1-a)*u+a*v≤v := by
  constructor
  · nlinarith [mul_nonneg ha (sub_nonneg.mpr h)]
  · nlinarith [mul_nonneg (sub_nonneg.mpr hb) (sub_nonneg.mpr h)]

theorem flux_dissipation (u v : ℝ) (h : 0<u+v) :
    0≤(v-u)*(2*(v-u)/(v+u)) := by
  rw [← mul_div_assoc]
  rw [show (v-u)*(2*(v-u))=2*(v-u)^2 by ring]
  exact div_nonneg (mul_nonneg (by norm_num) (sq_nonneg _)) (by linarith)

theorem energy_bound (e d t : ℝ) (hd : 0<d) (h : 2*d*t≤e) :
    t≤e/(2*d) := by
  apply (le_div_iff₀ (by linarith : 0<2*d)).2
  linarith [h]

end MathOS.GeometricFlowCompactness

#print axioms MathOS.GeometricFlowCompactness.rosenau_identity
#print axioms MathOS.GeometricFlowCompactness.curvature_ratio_lower
#print axioms MathOS.GeometricFlowCompactness.curvature_ratio_upper
#print axioms MathOS.GeometricFlowCompactness.convex_step
#print axioms MathOS.GeometricFlowCompactness.flux_dissipation
#print axioms MathOS.GeometricFlowCompactness.energy_bound
