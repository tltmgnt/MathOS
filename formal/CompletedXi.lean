import Mathlib

namespace MathOS.CompletedXi

/-- The algebraic prefactor is invariant under the functional reflection. -/
theorem reflection_prefactor (s : ℂ) :
    (1-s)*((1-s)-1)=s*(s-1) := by ring

/-- Symmetric Mellin contributions reconstruct the same value. -/
theorem reflection_mellin (s a b : ℂ) :
    1/2+s*(s-1)*(a+b)/2 =
      1/2+(1-s)*((1-s)-1)*(b+a)/2 := by ring

/-- Conjugate inputs on the critical line give a real sum. -/
theorem conjugate_sum (z : ℂ) :
    (z + star z).im = 0 := by simp

/-- The quadratic regularization has the correct value at the endpoints. -/
theorem completed_endpoints (a b : ℂ) :
    1/2+(0:ℂ)*(0-1)*a/2=1/2 ∧
      1/2+(1:ℂ)*(1-1)*b/2=1/2 := by norm_num

/-- An interval sign change for a continuous real function forces a zero. -/
theorem sign_change (f : ℝ → ℝ) (a b : ℝ) (hab : a ≤ b)
    (hf : ContinuousOn f (Set.Icc a b)) (ha : f a ≤ 0) (hb : 0 ≤ f b) :
    ∃ x ∈ Set.Icc a b, f x = 0 := by
  have h : (0:ℝ) ∈ Set.Icc (f a) (f b) := ⟨ha,hb⟩
  exact intermediate_value_Icc hab hf h

/-- Normalized product perturbations have an additive error budget. -/
theorem li_error_budget (a b c e : ℝ)
    (ha : |a| ≤ e) (hb : |b| ≤ e) (hc : |c| ≤ e) :
    |a+b+c| ≤ 3*e := by
  have h := le_trans (abs_add a b) (add_le_add ha hb)
  have h' := le_trans (abs_add (a+b) c) (add_le_add h hc)
  linarith

/-- Every finite synthetic determinant factor has reflection symmetry. -/
theorem determinant_even (z d : ℂ) :
    1+(-z)^2*d=1+z^2*d := by ring

end MathOS.CompletedXi

#print axioms MathOS.CompletedXi.reflection_prefactor
#print axioms MathOS.CompletedXi.reflection_mellin
#print axioms MathOS.CompletedXi.conjugate_sum
#print axioms MathOS.CompletedXi.completed_endpoints
#print axioms MathOS.CompletedXi.sign_change
#print axioms MathOS.CompletedXi.li_error_budget
#print axioms MathOS.CompletedXi.determinant_even
