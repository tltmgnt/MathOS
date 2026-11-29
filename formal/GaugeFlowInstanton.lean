import Mathlib

namespace MathOS.GaugeFlowInstanton

theorem orthogonal_split (x y : ℝ) :
    ((x+y)/2)^2+((x-y)/2)^2=(x^2+y^2)/2 := by ring

theorem signed_split (x y : ℝ) :
    ((x+y)/2)^2-((x-y)/2)^2=x*y := by ring

theorem energy_bound (p m : ℝ) (hp : 0≤p) (hm : 0≤m) :
    |p-m|≤p+m := by
  rw [abs_le]
  constructor <;> linarith

theorem radial_mass (z : ℚ) :
    z^2*(3-2*z)+(1-z)^2*(1+2*z)=1 := by ring

theorem radial_mass_lower (z : ℝ) (h : z≤1) :
    z^2≤z^2*(3-2*z) := by
  nlinarith [mul_nonneg (sq_nonneg z) (sub_nonneg.mpr h)]

theorem isotropic_decay (b : ℝ) (hb : 0≤b) :
    -12*b^3≤0 := by
  have h : 0≤b^3 := pow_nonneg hb 3
  linarith

end MathOS.GaugeFlowInstanton

#print axioms MathOS.GaugeFlowInstanton.orthogonal_split
#print axioms MathOS.GaugeFlowInstanton.signed_split
#print axioms MathOS.GaugeFlowInstanton.energy_bound
#print axioms MathOS.GaugeFlowInstanton.radial_mass
#print axioms MathOS.GaugeFlowInstanton.radial_mass_lower
#print axioms MathOS.GaugeFlowInstanton.isotropic_decay
