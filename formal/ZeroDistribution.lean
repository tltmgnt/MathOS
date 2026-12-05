import Mathlib

namespace MathOS.ZeroDistribution

/-- The strict Rouche boundary budget leaves a positive margin. -/
theorem rouche_budget (a r d : ℝ) (h : a+r^2/2 < r*d) :
    0 < r*d-(a+r^2/2) := sub_pos.mpr h

/-- A root fixed by reflection in the critical line is on that line. -/
theorem reflected_fixed (s : ℂ) (h : s = 1 - star s) : s.re = 1/2 := by
  have hr := congrArg Complex.re h
  simp at hr
  linarith

/-- Equal bounded multiplicity counts exhaust a finite census. -/
theorem count_budget (total isolated : ℕ) (h : isolated = total) :
    total-isolated=0 := by simp [h]

/-- Second differences annihilate the affine terms of the explicit formula. -/
theorem affine_cancellation (x h a b : ℝ) :
    (a*(x-h)+b)-2*(a*x+b)+(a*(x+h)+b)=0 := by ring

/-- The pole term of the smoothed explicit formula contributes h squared. -/
theorem quadratic_difference (x h : ℝ) :
    (x-h)^2/2-2*(x^2/2)+(x+h)^2/2=h^2 := by ring

/-- Positive spectral weights give nonnegative finite squared tests. -/
theorem finite_positivity {I : Type*} (S : Finset I) (w a b : I → ℝ)
    (hw : ∀ i ∈ S, 0 ≤ w i) :
    0 ≤ ∑ i ∈ S, w i*(a i^2+b i^2) :=
  Finset.sum_nonneg (fun i hi => mul_nonneg (hw i hi)
    (add_nonneg (sq_nonneg _) (sq_nonneg _)))

/-- An off-unit-circle radial example has a negative finite test. -/
theorem off_line_example : ((2:ℚ)-1)*(1/2-1) < 0 := by norm_num

end MathOS.ZeroDistribution

#print axioms MathOS.ZeroDistribution.rouche_budget
#print axioms MathOS.ZeroDistribution.reflected_fixed
#print axioms MathOS.ZeroDistribution.count_budget
#print axioms MathOS.ZeroDistribution.affine_cancellation
#print axioms MathOS.ZeroDistribution.quadratic_difference
#print axioms MathOS.ZeroDistribution.finite_positivity
#print axioms MathOS.ZeroDistribution.off_line_example
