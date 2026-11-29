import Mathlib

namespace MathOS.NSCriterionSynthesis

/-- Exact polynomial decomposition for the universal column bound. -/
theorem column_sos (C x y z : ℝ) :
    4*C*(C*(x^2+y^2+z^2)-(y^2+z^2+x*(y+z))) =
      (2*C*x-y-z)^2+2*(2*C*(C-1)-1)*(y^2+z^2)+(y-z)^2 := by
  ring

/-- The column bound is universal, not an inference from finitely many modes. -/
theorem universal_column (C x y z : ℝ) (hc : 0 < C)
    (hm : 0 ≤ 2*C*(C-1)-1) :
    y^2+z^2+x*(y+z) ≤ C*(x^2+y^2+z^2) := by
  have h : 0 ≤ 4*C*(C*(x^2+y^2+z^2)-(y^2+z^2+x*(y+z))) := by
    rw [column_sos]
    exact add_nonneg
      (add_nonneg (sq_nonneg _) (mul_nonneg (mul_nonneg (by norm_num) hm)
        (add_nonneg (sq_nonneg y) (sq_nonneg z)))) (sq_nonneg _)
  by_contra! hn
  have hneg := mul_neg_of_pos_of_neg (show 0 < 4*C by positivity) (sub_neg.mpr hn)
  exact (not_lt_of_ge h) hneg

/-- The rational direction (1,C,C) refutes every smaller positive candidate. -/
theorem column_obstruction (C : ℝ) (hc : 0 < C)
    (hm : 2*C*(C-1)-1 < 0) :
    C*(1+2*C^2) < 2*C^2+2*C := by
  have h := mul_neg_of_pos_of_neg hc hm
  nlinarith only [h]

/-- The sharp diffusion comparison follows from a sum of squares. -/
theorem diffusion_sos (x y z : ℝ) :
    (x+y+z)^2 ≤ 3*(x^2+y^2+z^2) := by
  nlinarith [sq_nonneg (x-y), sq_nonneg (y-z), sq_nonneg (z-x)]

/-- Strict absorption with independently established symbol constants. -/
theorem critical_absorption (a b z C d nu M D : ℝ)
    (hc : 0 ≤ C) (hb : 0 ≤ b) (ha : a ≤ M)
    (hz : z^2 ≤ a*b) (h : D+nu*d*b ≤ C*z^2) :
    D+(nu*d-C*M)*b ≤ 0 := by
  have h1 := mul_le_mul_of_nonneg_right ha hb
  have h2 := mul_le_mul_of_nonneg_left (hz.trans h1) hc
  nlinarith only [h,h2]

end MathOS.NSCriterionSynthesis

#print axioms MathOS.NSCriterionSynthesis.column_sos
#print axioms MathOS.NSCriterionSynthesis.universal_column
#print axioms MathOS.NSCriterionSynthesis.column_obstruction
#print axioms MathOS.NSCriterionSynthesis.diffusion_sos
#print axioms MathOS.NSCriterionSynthesis.critical_absorption
