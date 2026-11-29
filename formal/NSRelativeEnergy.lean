import Mathlib

namespace MathOS.NSRelativeEnergy

/-- The quadratic Young bound used for residual work. -/
theorem residual_young (x y l : ℝ) (hl : 0 < l) :
    2*x*y ≤ l*x^2+y^2/l := by
  have h : 2*x*y ≤ (l^2*x^2+y^2)/l := by
    apply (le_div_iff₀ hl).2
    nlinarith [sq_nonneg (l*x-y)]
  calc
    2*x*y ≤ (l^2*x^2+y^2)/l := h
    _ = l*x^2+y^2/l := by field_simp [ne_of_gt hl] <;> ring

/-- Absorb relative strain and residual work into the energy inequality. -/
theorem relative_step (Y D S R L F : ℝ)
    (h : Y+D=R-S) (hs : -S ≤ L) (hr : R ≤ F) :
    Y+D ≤ L+F := by linarith

/-- A nonnegative accumulated dissipation may be dropped from an envelope. -/
theorem dissipation_drop (Y D B : ℝ) (hd : 0 ≤ D)
    (h : Y+D ≤ B) : Y ≤ B := by linarith

/-- A zero prefactor forces a zero energy distance. -/
theorem zero_prefactor (Y A : ℝ) (hy : 0 ≤ Y)
    (h : Y ≤ 0 * Real.exp A) : Y = 0 := by
  simp only [zero_mul] at h
  exact le_antisymm h hy

/-- Adjacent stability exponents add without materializing exponential growth. -/
theorem compose_growth (B A C : ℝ) :
    (B*Real.exp A)*Real.exp C = B*Real.exp (A+C) := by
  rw [Real.exp_add]
  ring

end MathOS.NSRelativeEnergy

#print axioms MathOS.NSRelativeEnergy.residual_young
#print axioms MathOS.NSRelativeEnergy.relative_step
#print axioms MathOS.NSRelativeEnergy.dissipation_drop
#print axioms MathOS.NSRelativeEnergy.zero_prefactor
#print axioms MathOS.NSRelativeEnergy.compose_growth
