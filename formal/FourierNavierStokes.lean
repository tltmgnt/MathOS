import Mathlib

namespace MathOS.FourierNavierStokes

/-- The longitudinal correction to a divergence-free velocity contributes
    zero to its energy pairing. This holds componentwise over the reals. -/
theorem projected_pairing (k₁ k₂ k₃ u₁ u₂ u₃ v₁ v₂ v₃ a : ℝ)
    (hu : k₁*u₁ + k₂*u₂ + k₃*u₃ = 0) :
    u₁*(v₁-a*k₁) + u₂*(v₂-a*k₂) + u₃*(v₃-a*k₃) =
      u₁*v₁ + u₂*v₂ + u₃*v₃ := by
  calc
    _ = u₁*v₁ + u₂*v₂ + u₃*v₃ - a*(k₁*u₁+k₂*u₂+k₃*u₃) := by ring
    _ = _ := by rw [hu]; ring

/-- The Leray projection removes the longitudinal component at nonzero
    frequencies. -/
theorem projection_divergence_free (k₁ k₂ k₃ v₁ v₂ v₃ : ℝ)
    (h : k₁^2 + k₂^2 + k₃^2 ≠ 0) :
    let a := (k₁*v₁+k₂*v₂+k₃*v₃)/(k₁^2+k₂^2+k₃^2)
    k₁*(v₁-a*k₁)+k₂*(v₂-a*k₂)+k₃*(v₃-a*k₃) = 0 := by
  dsimp
  field_simp [h] <;> ring

/-- Local algebra behind pairing opposite terms in a transport-energy
    triad: the three wave vectors sum to zero and the advecting velocity
    is perpendicular to its wave vector. -/
theorem triad_factor_cancellation (p₁ p₂ p₃ q₁ q₂ q₃ u₁ u₂ u₃ a : ℝ)
    (hp : p₁*u₁+p₂*u₂+p₃*u₃ = 0) :
    (q₁*u₁+q₂*u₂+q₃*u₃)*a +
      ((-p₁-q₁)*u₁+(-p₂-q₂)*u₂+(-p₃-q₃)*u₃)*a = 0 := by
  calc
    _ = -(p₁*u₁+p₂*u₂+p₃*u₃)*a := by ring
    _ = 0 := by rw [hp]; ring

/-- Modewise inequality used for the mean-zero periodic Poincare bound. -/
theorem modal_poincare (weight amplitude : ℝ)
    (hw : 1 ≤ weight) (ha : 0 ≤ amplitude) :
    amplitude ≤ weight*amplitude := by
  nlinarith [mul_nonneg (sub_nonneg.mpr hw) ha]

/-- Given the energy identity and nonnegative viscosity/dissipation,
    instantaneous energy cannot increase. -/
theorem energy_rate_nonpositive (nu diss rate : ℝ)
    (hn : 0 ≤ nu) (hd : 0 ≤ diss) (h : rate = -(nu*diss)) :
    rate ≤ 0 := by
  rw [h]
  exact neg_nonpos.mpr (mul_nonneg hn hd)

end MathOS.FourierNavierStokes

#print axioms MathOS.FourierNavierStokes.projected_pairing
#print axioms MathOS.FourierNavierStokes.projection_divergence_free
#print axioms MathOS.FourierNavierStokes.triad_factor_cancellation
#print axioms MathOS.FourierNavierStokes.modal_poincare
#print axioms MathOS.FourierNavierStokes.energy_rate_nonpositive
