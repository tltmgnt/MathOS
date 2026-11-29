import Mathlib

namespace MathOS.ConstructiveSchwinger

theorem wick_shift (x : ℝ) :
    (x^2-3)^2=x^4-6*x^2+9 := by ring

theorem wick_positive (x : ℝ) : 0 ≤ (x^2-3)^2 := sq_nonneg _

theorem covariance_difference (r : ℝ) :
    24+24-2*(24*r^4)=48*(1-r^4) := by ring

theorem covariance_bound (r : ℝ) (h : 0 ≤ r) (hr : r ≤ 1) :
    1-r^4 ≤ 4*(1-r) := by
  have h₂ : 0 ≤ r^2+2*r+3 := by nlinarith [sq_nonneg r]
  nlinarith [mul_nonneg (sq_nonneg (1-r)) h₂]

theorem gap_lower (m l e f : ℝ) (he : e ≤ 6*l) (hf : m ≤ f) :
    m-6*l ≤ f-e := by linarith

theorem positive_reflection (a b : ℝ) (h : 0 ≤ a) :
    0 ≤ a*b^2 := mul_nonneg h (sq_nonneg _)

end MathOS.ConstructiveSchwinger

#print axioms MathOS.ConstructiveSchwinger.wick_shift
#print axioms MathOS.ConstructiveSchwinger.wick_positive
#print axioms MathOS.ConstructiveSchwinger.covariance_difference
#print axioms MathOS.ConstructiveSchwinger.covariance_bound
#print axioms MathOS.ConstructiveSchwinger.gap_lower
#print axioms MathOS.ConstructiveSchwinger.positive_reflection
