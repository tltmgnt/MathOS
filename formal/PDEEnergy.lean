import Mathlib

namespace MathOS.PDEEnergy

/-- A rational majorant for the convection coefficient in the H1 argument. -/
theorem convection_majorant (nu x : ℝ) (hn : 0 < nu) :
    8*x ≤ (nu^2+64*x^2)/(2*nu) := by
  apply (le_div_iff₀ (by positivity : 0 < 2*nu)).2
  nlinarith [sq_nonneg (nu-8*x)]

/-- The strict H1 threshold gives positive absorption. -/
theorem absorption (nu E : ℝ) (hn : 0 < nu) (h : 64*E < nu^2) :
    0 < nu-(nu^2+64*E)/(2*nu) := by
  apply sub_pos.mpr
  apply (div_lt_iff₀ (by positivity : 0 < 2*nu)).2
  nlinarith

/-- The Young inequality in the endpoint Serrin estimate. -/
theorem young_velocity (nu a b : ℝ) (hn : 0 < nu) :
    2*a*b ≤ nu*b^2+a^2/nu := by
  have h := sq_nonneg (nu*b-a)
  apply (le_of_mul_le_mul_left ?_ hn)
  calc
    nu*(2*a*b) ≤ nu*(nu*b^2)+a^2 := by nlinarith
    _ = nu*(nu*b^2+a^2/nu) := by field_simp; ring

/-- The unweighted relative-energy source estimate. -/
theorem residual_young (a b : ℝ) : 2*a*b ≤ a^2+b^2 := by
  nlinarith [sq_nonneg (a-b)]

/-- Local energy integration by parts leaves the residual work visible. -/
theorem local_energy_balance (start finish diss time flux diffusion work : ℝ)
    (h : finish-start+diss=time+flux+diffusion+work) :
    finish+diss=start+time+flux+diffusion+work := by linarith

/-- A modal exponential dissipation primitive is the energy loss. -/
theorem modal_energy_loss (C r t : ℝ) :
    HasDerivAt (fun s : ℝ => C*(1-Real.exp (-r*s)))
      (r*C*Real.exp (-r*t)) t := by
  have h := (hasDerivAt_id t).const_mul (-r)
  have he := h.exp
  have hh := ((hasDerivAt_const t (1:ℝ)).sub he).const_mul C
  convert hh using 1 <;> simp only [id_eq] <;> ring

/-- Poincare absorption at a nonzero Fourier mode. -/
theorem poincare_absorption (a weight gap : ℝ) (hw : 1 ≤ weight)
    (hg : 0 ≤ gap) : gap*a^2 ≤ gap*(weight*a^2) := by
  exact mul_le_mul_of_nonneg_left
    (by simpa using mul_le_mul_of_nonneg_right hw (sq_nonneg a)) hg

end MathOS.PDEEnergy

#print axioms MathOS.PDEEnergy.convection_majorant
#print axioms MathOS.PDEEnergy.absorption
#print axioms MathOS.PDEEnergy.young_velocity
#print axioms MathOS.PDEEnergy.residual_young
#print axioms MathOS.PDEEnergy.local_energy_balance
#print axioms MathOS.PDEEnergy.modal_energy_loss
#print axioms MathOS.PDEEnergy.poincare_absorption
