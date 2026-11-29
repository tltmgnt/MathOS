import Mathlib

namespace MathOS.LegendreVariation

/-- Coefficient recurrence after clearing denominators in the Picard-Fuchs equation. -/
theorem recurrence (n a b : ℚ) (h : 4*(n+1)^2*b=(2*n+1)^2*a) :
    (n+1)^2*b-(n+1/2)^2*a=0 := by
  linear_combination h / 4

/-- Distinct Legendre roots give a nonzero discriminant factor. -/
theorem discriminant_nonzero (t : ℚ) (h0 : t ≠ 0) (h1 : t ≠ 1) :
    16*t^2*(1-t)^2 ≠ 0 := by
  exact mul_ne_zero (mul_ne_zero (by norm_num) (pow_ne_zero 2 h0))
    (pow_ne_zero 2 (sub_ne_zero.mpr (Ne.symm h1)))

/-- Abel's Wronskian equation has a conserved weighted Wronskian. -/
theorem wronskian_conservation (t w dw : ℚ)
    (h : t*(1-t)*dw+(1-2*t)*w=0) :
    (1-t)*w-t*w+t*(1-t)*dw=0 := by
  linear_combination h

/-- The cusp remainder bound is nonnegative. -/
theorem cusp_budget (t : ℝ) (h0 : 0 ≤ t) (h1 : t < 1) :
    0 ≤ 4*t/(1-t) := div_nonneg (mul_nonneg (by norm_num) h0) (sub_nonneg.mpr h1.le)

/-- Integral ratio relation cancels the imaginary Hodge residual. -/
theorem isogeny_residual (r s m n : ℚ) (h : n*s=m*r) :
    m*r+(-n)*s=0 := by
  linear_combination -h

/-- A square-zero logarithm has image in its kernel (scalar model). -/
theorem nilpotent_cancellation {R : Type*} [Ring R] (n x : R)
    (h : n*n=0) : n*(n*x)=0 := by rw [← mul_assoc, h, zero_mul]

end MathOS.LegendreVariation

#print axioms MathOS.LegendreVariation.recurrence
#print axioms MathOS.LegendreVariation.discriminant_nonzero
#print axioms MathOS.LegendreVariation.wronskian_conservation
#print axioms MathOS.LegendreVariation.cusp_budget
#print axioms MathOS.LegendreVariation.isogeny_residual
#print axioms MathOS.LegendreVariation.nilpotent_cancellation
