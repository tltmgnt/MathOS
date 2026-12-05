import Mathlib

namespace MathOS.NonabelianHaar

/-- Character density remains positive inside the strict envelope. -/
theorem density_positive (f B : ℝ) (h : |f| ≤ B) (hb : B < 1) :
    0 < 1+f := by
  have hf := (abs_le.mp h).1
  linarith

/-- Normalized character eigenvalues are nonnegative. -/
theorem sector_positive (a d : ℝ) (ha : 0 ≤ a) (hd : 0 < d) :
    0 ≤ a/d := div_nonneg ha (le_of_lt hd)

/-- Exact block convolution composes multiplicatively. -/
theorem block_composition (r : ℝ) (m n : ℕ) :
    (r^m)^n=r^(m*n) := (pow_mul r m n).symm

/-- Positive spectral coefficients make a finite reflection form positive. -/
theorem reflection_positive {I : Type*} (S : Finset I) (r v : I → ℝ)
    (hr : ∀ i ∈ S, 0 ≤ r i) :
    0 ≤ ∑ i ∈ S, r i*(v i)^2 :=
  Finset.sum_nonneg (fun i hi => mul_nonneg (hr i hi) (sq_nonneg _))

/-- A rational strict geometric ratio has a positive denominator. -/
theorem geometric_denominator (q : ℝ) (hq : q < 1) :
    0 < 1-q := sub_pos.mpr hq

/-- Rearranged sufficient polymer bound. -/
theorem polymer_budget (q c : ℝ) (hq : q < 1) (hc : c+q ≤ 1) :
    c/(1-q) ≤ 1 := by
  apply (div_le_iff₀ (sub_pos.mpr hq)).2
  linarith

/-- Strictly contractive positive transfer spectrum has a logarithmic gap. -/
theorem logarithmic_gap (r h : ℝ) (hr : 0 < r) (hh : 0 < h) :
    (1-r)/h ≤ -Real.log r/h := by
  apply (div_le_div_iff_of_pos_right hh).2
  have hl := Real.log_le_sub_one_of_pos hr
  linarith

/-- Keeping a fixed upper rate away from one forces tension lower bounds. -/
theorem tension_bound (r h c : ℝ) (hh : 0 < h) (hc : c*h ≤ 1-r) :
    c ≤ (1-r)/h := (le_div_iff₀ hh).2 hc

end MathOS.NonabelianHaar

#print axioms MathOS.NonabelianHaar.density_positive
#print axioms MathOS.NonabelianHaar.sector_positive
#print axioms MathOS.NonabelianHaar.block_composition
#print axioms MathOS.NonabelianHaar.reflection_positive
#print axioms MathOS.NonabelianHaar.geometric_denominator
#print axioms MathOS.NonabelianHaar.polymer_budget
#print axioms MathOS.NonabelianHaar.logarithmic_gap
#print axioms MathOS.NonabelianHaar.tension_bound
