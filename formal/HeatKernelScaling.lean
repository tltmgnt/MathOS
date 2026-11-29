import Mathlib

namespace MathOS.HeatKernelScaling

/-- The SU2 Casimir is bounded below by the quadratic shell weight. -/
theorem su2_casimir (j : ℝ) (hj : 0 ≤ j) :
    j^2/4 ≤ j*(j+2)/4 := by linarith

/-- The SU3 Casimir controls the sum of highest-weight coordinates. -/
theorem su3_casimir (p q : ℝ) (hp : 0 ≤ p) (hq : 0 ≤ q) :
    (p+q)^2/4 ≤ (p^2+p*q+q^2+3*p+3*q)/3 := by
  nlinarith [sq_nonneg (p-q)]

/-- Heat evolution composes exactly at each spectral value. -/
theorem heat_semigroup (s t c : ℝ) :
    Real.exp (-s*c)*Real.exp (-t*c)=Real.exp (-(s+t)*c) := by
  rw [← Real.exp_add]
  congr 1
  ring

/-- Exact area refinement. -/
theorem area_refinement (a b : ℝ) (hb : b ≠ 0) :
    a/b*b=a := div_mul_cancel₀ a hb

/-- One-loop inverse coupling evolves affinely. -/
theorem inverse_flow (x b s : ℝ) (hx : x ≠ 0) :
    (1+b*x*s)/x=1/x+b*s := by
  rw [add_div]
  congr 1
  calc
    b*x*s/x = b*s*x/x := by ring
    _ = b*s := by rw [mul_div_cancel_right₀ _ hx]

/-- Positive inverse coupling implies the ultraviolet tolerance. -/
theorem uv_bound (x e : ℝ) (hx : 0 < x) (he : 0 < e)
    (h : 1/e < x) : 1/x < e := by
  have h₁ := (div_lt_iff₀ he).mp h
  exact (div_lt_iff₀ hx).2 (by simpa [mul_comm] using h₁)

/-- Exponential defect is bounded by heat time times Casimir. -/
theorem exponential_defect (x : ℝ) :
    1-Real.exp (-x) ≤ x := by
  have h := Real.add_one_le_exp (-x)
  linarith

end MathOS.HeatKernelScaling

#print axioms MathOS.HeatKernelScaling.su2_casimir
#print axioms MathOS.HeatKernelScaling.su3_casimir
#print axioms MathOS.HeatKernelScaling.heat_semigroup
#print axioms MathOS.HeatKernelScaling.area_refinement
#print axioms MathOS.HeatKernelScaling.inverse_flow
#print axioms MathOS.HeatKernelScaling.uv_bound
#print axioms MathOS.HeatKernelScaling.exponential_defect
