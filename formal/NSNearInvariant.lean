import Mathlib

namespace MathOS.NSNearInvariant

/-- Young's inequality with the interpolation variables already factored. -/
theorem mixed_young (V x y delta : ℝ) (hd : 0 < delta) :
    2*V*x*y ≤ delta*y^2/2 + 2*V^2*x^2/delta := by
  have h : 2*V*x*y*delta ≤ delta^2*y^2/2 + 2*V^2*x^2 := by
    nlinarith [sq_nonneg (delta*y-2*V*x)]
  have h' : 2*V*x*y ≤ (delta^2*y^2/2+2*V^2*x^2)/delta :=
    (le_div_iff₀ hd).2 h
  calc
    2*V*x*y ≤ (delta^2*y^2/2+2*V^2*x^2)/delta := h'
    _ = delta*y^2/2+2*V^2*x^2/delta := by
      field_simp [ne_of_gt hd] <;> ring

/-- Restrict the perturbation norm to a strict absorption radius. -/
theorem barrier_margin (a b R nu z V D : ℝ)
    (ha : a ≤ R) (hb : 0 ≤ b)
    (hz : z^2 ≤ a*b) (h : D+nu*b ≤ z^2+2*V*z) :
    D+(nu-R)*b ≤ 2*V*z := by
  have h1 := mul_le_mul_of_nonneg_right ha hb
  linarith [hz.trans h1]

/-- Integrating the absorbed differential inequality gives a dissipation budget. -/
theorem integrated_budget (B M R A delta : ℝ)
    (hd : 0 < delta) (h : delta*B/2 ≤ M+R*A) :
    B ≤ 2*(M+R*A)/delta := by
  apply (le_div_iff₀ hd).2
  nlinarith

/-- Total squared mass is bounded by twice the two squared masses. -/
theorem total_mass (v w : ℝ) :
    (v+w)^2 ≤ 2*(v^2+w^2) := by
  nlinarith [sq_nonneg (v-w)]

/-- A verified strict envelope rules out reaching the barrier. -/
theorem no_barrier_contact (a bound R : ℝ)
    (ha : a ≤ bound) (h : bound < R) : a < R :=
  ha.trans_lt h

/-- A zero perturbation prefactor stays zero under the exponential envelope. -/
theorem zero_perturbation (a A : ℝ) (ha : 0 ≤ a)
    (h : a ≤ 0*Real.exp A) : a=0 := by
  simp only [zero_mul] at h
  exact le_antisymm h ha

end MathOS.NSNearInvariant

#print axioms MathOS.NSNearInvariant.mixed_young
#print axioms MathOS.NSNearInvariant.barrier_margin
#print axioms MathOS.NSNearInvariant.integrated_budget
#print axioms MathOS.NSNearInvariant.total_mass
#print axioms MathOS.NSNearInvariant.no_barrier_contact
#print axioms MathOS.NSNearInvariant.zero_perturbation
