import Mathlib

namespace MathOS.NSCritical

/-- The integer l1 frequency controls the Euclidean diffusion symbol. -/
theorem frequency_diffusion (a b c : ℝ) :
    (|a|+|b|+|c|)^2 ≤ 3*(a^2+b^2+c^2) := by
  nlinarith [sq_nonneg (|a|-|b|), sq_nonneg (|a|-|c|),
    sq_nonneg (|b|-|c|), sq_abs a, sq_abs b, sq_abs c]

/-- The strict critical margin absorbs the nonlinear majorant. -/
theorem critical_absorption (nu M x y : ℝ)
    (hx : x ≤ M) (hy : 0 ≤ y) :
    3*x*y - nu*y/3 ≤ -(nu/3-3*M)*y := by
  nlinarith [mul_nonneg (sub_nonneg.mpr hx) hy]

/-- The elementary Young inequality used after Fourier interpolation. -/
theorem young_absorption (x y nu : ℝ) (hn : 0 < nu) :
    x*y ≤ nu*x^2/6 + 3*y^2/(2*nu) := by
  have h : x*y ≤ (nu^2*x^2+9*y^2)/(6*nu) := by
    apply (le_div_iff₀ (show 0 < 6*nu by positivity)).2
    nlinarith [sq_nonneg (nu*x-3*y)]
  calc
    x*y ≤ (nu^2*x^2+9*y^2)/(6*nu) := h
    _ = nu*x^2/6 + 3*y^2/(2*nu) := by
      field_simp [ne_of_gt hn] <;> ring

/-- Homogeneous critical scaling for a positive frequency. -/
theorem critical_scaling (a k d : ℝ) (hk : k ≠ 0) (hd : d ≠ 0) :
    (d*a)/(d*k) = a/k := by
  field_simp [hk, hd]
  ring

end MathOS.NSCritical

#print axioms MathOS.NSCritical.frequency_diffusion
#print axioms MathOS.NSCritical.critical_absorption
#print axioms MathOS.NSCritical.young_absorption
#print axioms MathOS.NSCritical.critical_scaling
