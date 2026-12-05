import Mathlib

namespace MathOS.NSLocalized

/-- Local Euclidean energy scales with one inverse power, unlike torus energy. -/
theorem local_energy_scaling (E d : ℝ) (hd : d ≠ 0) :
    d^2*E/d^3 = E/d := by
  field_simp [hd] <;> ring

/-- The gradient-energy time integral has the same scaling. -/
theorem local_dissipation_scaling (D d : ℝ) (hd : d ≠ 0) :
    d^4*D/(d^3*d^2) = D/d := by
  field_simp [hd] <;> ring

/-- Dividing by the rescaled radius preserves the local energy quantity. -/
theorem dimensionless_energy (E R d : ℝ) (hR : R ≠ 0) (hd : d ≠ 0) :
    (E/d)/(R/d) = E/R := by
  field_simp [hR, hd] <;> ring

/-- The three-dimensional backward-profile drift contributes negative half energy. -/
theorem backward_drift (E A : ℝ) :
    E + (-3*E-A)/2 = -E/2-A/2 := by ring

/-- A nonzero leading normal coefficient cannot vanish under positive diffusion. -/
theorem leading_diffusion (nu a m : ℝ) (hnu : 0 < nu)
    (ha : a ≠ 0) (hm : 2 ≤ m) :
    nu*m*(m-1)*a ≠ 0 := by
  have h1 : m ≠ 0 := by linarith
  have h2 : m-1 ≠ 0 := by linarith
  exact mul_ne_zero (mul_ne_zero (mul_ne_zero (ne_of_gt hnu) h1) h2) ha

end MathOS.NSLocalized

#print axioms MathOS.NSLocalized.local_energy_scaling
#print axioms MathOS.NSLocalized.local_dissipation_scaling
#print axioms MathOS.NSLocalized.dimensionless_energy
#print axioms MathOS.NSLocalized.backward_drift
#print axioms MathOS.NSLocalized.leading_diffusion
