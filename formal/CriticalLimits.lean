import Mathlib

namespace MathOS.CriticalLimits

/-- The elementary pointwise truncation underlying uniform integrability. -/
theorem truncation (x K : ℝ) (p q : ℕ) (hK : 0 < K)
    (hx : K ≤ x) :
    x^p ≤ x^(p+q)/K^q := by
  have hpow : K^q ≤ x^q := pow_le_pow_left₀ (le_of_lt hK) hx q
  apply (le_div_iff₀ (pow_pos hK q)).2
  rw [pow_add]
  exact mul_le_mul_of_nonneg_left hpow (pow_nonneg (le_trans (le_of_lt hK) hx) p)

/-- Three terms each controlled by a quarter of a positive budget. -/
theorem vitali_budget (a b c e : ℝ) (he : 0 < e)
    (ha : a ≤ e/4) (hb : b ≤ e/4) (hc : c ≤ e/4) :
    a+b+c < e := by linarith

/-- Scalar quadratic nonlinearity factorization. -/
theorem quadratic_difference (u v : ℝ) :
    u^2-v^2=(u-v)*(u+v) := by ring

/-- Critical fourth-power scaling cancels volume scaling in dimension four. -/
theorem fourth_scaling (s a : ℝ) (hs : s ≠ 0) :
    (a/s)^4*s^4=a^4 := by
  field_simp

/-- The gradient energy also has critical scaling in dimension four. -/
theorem gradient_scaling (s a : ℝ) (hs : s ≠ 0) :
    (a/s^2)^2*s^4=a^2 := by
  field_simp
  exact Or.inl (by ring)

/-- A positive annular contribution makes cumulative energy monotone. -/
theorem cumulative_energy (a b annulus : ℝ)
    (h : b=a+annulus) (hn : 0 ≤ annulus) : a ≤ b := by linarith

/-- Two disjoint profile budgets add, including their test errors. -/
theorem error_add (x y a b : ℝ) (hx : |x| ≤ a) (hy : |y| ≤ b) :
    |x+y| ≤ a+b :=
  le_trans (abs_add _ _) (add_le_add hx hy)

end MathOS.CriticalLimits

#print axioms MathOS.CriticalLimits.truncation
#print axioms MathOS.CriticalLimits.vitali_budget
#print axioms MathOS.CriticalLimits.quadratic_difference
#print axioms MathOS.CriticalLimits.fourth_scaling
#print axioms MathOS.CriticalLimits.gradient_scaling
#print axioms MathOS.CriticalLimits.cumulative_energy
#print axioms MathOS.CriticalLimits.error_add
