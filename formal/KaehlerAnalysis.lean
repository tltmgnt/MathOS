import Mathlib

namespace MathOS.KaehlerAnalysis

/-- The Dolbeault symbol is half the real symbol. -/
theorem dolbeault_symbol (x y a : ℝ) :
    2*((x^2+y^2)/(2*a))=(x^2+y^2)/a := by
  by_cases h : a=0
  · simp [h]
  · field_simp [h]
    ring

/-- A nonzero frequency has strictly positive symbol. -/
theorem positive_symbol (x y a : ℝ) (ha : 0<a)
    (h : x≠0 ∨ y≠0) : 0<(x^2+y^2)/a := by
  apply div_pos _ ha
  rcases h with hx | hy
  · exact add_pos_of_pos_of_nonneg (sq_pos_of_ne_zero hx) (sq_nonneg y)
  · exact add_pos_of_nonneg_of_pos (sq_nonneg x) (sq_pos_of_ne_zero hy)

/-- A uniform lower spectral bound gives the Green estimate factor. -/
theorem green_factor (l b : ℝ) (hb : 0<b) (h : b≤l) :
    (1+2*l)/l ≤ 2+1/b := by
  have hl : 0<l := lt_of_lt_of_le hb h
  have hh : (1:ℝ)/l ≤ 1/b := by
    apply (div_le_div_iff₀ hl hb).2
    linarith
  have he : (1+2*l)/l=2+1/l := by field_simp [ne_of_gt hl]; ring
  rw [he]
  linarith

/-- Fubini-Study rank-one determinant factor in dimension two. -/
theorem fs_det (x y : ℚ) :
    (1+x+y-x)*(1+x+y-y)-x*y=1+x+y := by ring

/-- Rank-one metric lower bound from the Cauchy-Schwarz inequality. -/
theorem fs_positive (s q v r : ℝ) (h : s=1+q) (hr : r≤q*v) :
    v≤s*v-r := by
  rw [h]
  nlinarith

/-- The commutator with a scalar degree operator changes by two. -/
theorem degree_shift (n k : ℤ) :
    (n-(k+2))-(n-k) = -2 := by ring

end MathOS.KaehlerAnalysis

#print axioms MathOS.KaehlerAnalysis.dolbeault_symbol
#print axioms MathOS.KaehlerAnalysis.positive_symbol
#print axioms MathOS.KaehlerAnalysis.green_factor
#print axioms MathOS.KaehlerAnalysis.fs_det
#print axioms MathOS.KaehlerAnalysis.fs_positive
#print axioms MathOS.KaehlerAnalysis.degree_shift
