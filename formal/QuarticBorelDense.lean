import Mathlib

namespace MathOS.QuarticBorelDense

theorem gaussian_ratio_bound (n : ℝ) (hn : 0 ≤ n) :
    (4*n+1)*(4*n+3) ≤ 16*(n+1)^2 := by nlinarith

theorem shifted_square (x v : ℝ) :
    (x^2-3*v)^2=x^4-6*v*x^2+9*v^2 := by ring

theorem dense_hessian (u l v : ℝ) (h : 12*l*v ≤ u/2) :
    u/2 ≤ u-12*l*v := by linarith

theorem influence_ratio (m k : ℝ) (hm : 0 < m) (hk : 0 ≤ k) :
    4*k/(m+4*k) < 1 := by
  apply (div_lt_iff₀ (by linarith : 0 < m+4*k)).2
  linarith

theorem schur_positive (a d b : ℝ) (hd : 0 < d) (h : b^2 < a*d) :
    0 < a-b^2/d := by
  apply sub_pos.mpr
  exact (div_lt_iff₀ hd).2 h

theorem counterterm_obstruction (u l v : ℝ) (h : u ≤ 12*l*v) :
    u-12*l*v ≤ 0 := by linarith

end MathOS.QuarticBorelDense

#print axioms MathOS.QuarticBorelDense.gaussian_ratio_bound
#print axioms MathOS.QuarticBorelDense.shifted_square
#print axioms MathOS.QuarticBorelDense.dense_hessian
#print axioms MathOS.QuarticBorelDense.influence_ratio
#print axioms MathOS.QuarticBorelDense.schur_positive
#print axioms MathOS.QuarticBorelDense.counterterm_obstruction
