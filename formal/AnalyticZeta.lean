import Mathlib

namespace MathOS.AnalyticZeta

/-- A positive coordinate certifies that a complex rectangle avoids zero. -/
theorem coordinate_excludes_zero (z : ℂ) (a : ℝ) (ha : 0 < a)
    (h : a ≤ z.re) : z ≠ 0 := by
  intro hz
  rw [hz, Complex.zero_re] at h
  linarith

/-- Straight interpolation stays within a coordinate interval. -/
theorem convex_coordinate (a b x y t : ℝ) (ht : 0 ≤ t) (ht' : t ≤ 1)
    (hx : a ≤ x) (hy : a ≤ y) (hx' : x ≤ b) (hy' : y ≤ b) :
    a ≤ (1-t)*x+t*y ∧ (1-t)*x+t*y ≤ b := by
  have h : 0 ≤ 1-t := by linarith
  constructor
  · nlinarith [mul_nonneg h (sub_nonneg.mpr hx), mul_nonneg ht (sub_nonneg.mpr hy)]
  · nlinarith [mul_nonneg h (sub_nonneg.mpr hx'), mul_nonneg ht (sub_nonneg.mpr hy')]

/-- A segment in a strictly positive half-plane cannot meet zero. -/
theorem convex_nonzero (x y t : ℝ) (hx : 0 < x) (hy : 0 < y)
    (ht : 0 ≤ t) (ht' : t ≤ 1) : 0 < (1-t)*x+t*y := by
  rcases eq_or_lt_of_le ht with h | h
  · rw [← h]
    simpa using hx
  · have h₁ : 0 ≤ (1-t)*x := mul_nonneg (sub_nonneg.mpr ht') (le_of_lt hx)
    have h₂ : 0 < t*y := mul_pos h hy
    linarith

/-- Pole regularization eliminates the explicit simple-pole term. -/
theorem regularization (s a b : ℂ) (hs : s ≠ 1) :
    (s-1)*(a+b/(s-1))=(s-1)*a+b := by
  have h : s-1 ≠ 0 := sub_ne_zero.mpr hs
  rw [mul_add, mul_comm (s-1) (b/(s-1)), div_mul_cancel₀ b h]

/-- Uniform real error bounds may be added. -/
theorem tail_budget (x y a b : ℝ) (hx : |x| ≤ a) (hy : |y| ≤ b) :
    |x+y| ≤ a+b := le_trans (abs_add _ _) (add_le_add hx hy)

/-- Strict positivity of a certified lower endpoint. -/
theorem li_lower_positive (gamma logpi ell : ℝ)
    (h : ell ≤ 1+gamma/2-logpi/2) (hp : 0 < ell) :
    0 < 1+gamma/2-logpi/2 := lt_of_lt_of_le hp h

/-- Even spectral determinant factors are invariant under reflection. -/
theorem spectral_factor (z g : ℂ) :
    (-z)^2+g^2=z^2+g^2 := by ring

end MathOS.AnalyticZeta

#print axioms MathOS.AnalyticZeta.coordinate_excludes_zero
#print axioms MathOS.AnalyticZeta.convex_coordinate
#print axioms MathOS.AnalyticZeta.convex_nonzero
#print axioms MathOS.AnalyticZeta.regularization
#print axioms MathOS.AnalyticZeta.tail_budget
#print axioms MathOS.AnalyticZeta.li_lower_positive
#print axioms MathOS.AnalyticZeta.spectral_factor
