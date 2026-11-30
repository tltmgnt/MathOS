import Mathlib

namespace MathOS.MultiscaleEffectiveActions

theorem shell_positive (m t : ℝ) (hm : 0 < m) (ht : 0 ≤ t) :
    0 < m / (1 + m*t) := by
  exact div_pos hm (by nlinarith [mul_nonneg hm.le ht])

theorem shell_composition (m s t : ℝ) (hm : 0 < m)
    (hs : 0 ≤ s) (ht : 0 ≤ t) :
    (m/(1+m*s))/(1+(m/(1+m*s))*t)=m/(1+m*(s+t)) := by
  have h1 : 0 < 1+m*s := by nlinarith [mul_nonneg hm.le hs]
  have h2 : 0 < 1+m*(s+t) := by nlinarith [mul_nonneg hm.le (add_nonneg hs ht)]
  have h3 : 0 < 1+(m/(1+m*s))*t := by
    nlinarith [mul_nonneg (div_nonneg hm.le h1.le) ht]
  field_simp [ne_of_gt h1, ne_of_gt h2, ne_of_gt h3, ne_of_gt hm] <;> ring <;> simp

theorem schur_floor (a b d m : ℝ) (hd : 0 < d)
    (h : b^2 ≤ (a-m)*d) : m ≤ a-b^2/d := by
  have h' : b^2/d ≤ a-m := (div_le_iff₀ hd).2 h
  linarith

theorem remainder_accumulation (r s e f : ℝ)
    (hr : |r| ≤ e) (hs : |s| ≤ f) : |r+s| ≤ e+f := by
  exact le_trans (abs_add_le r s) (add_le_add hr hs)

theorem wick_mass_requirement (m g v target : ℝ) :
    target ≤ m-12*g*v ↔ target+12*g*v ≤ m := by
  constructor <;> intro h <;> linarith

theorem gaussian_power_four (p : ℝ) : 4-p*(4-2)/2=4-p := by ring

end MathOS.MultiscaleEffectiveActions

#print axioms MathOS.MultiscaleEffectiveActions.shell_positive
#print axioms MathOS.MultiscaleEffectiveActions.shell_composition
#print axioms MathOS.MultiscaleEffectiveActions.schur_floor
#print axioms MathOS.MultiscaleEffectiveActions.remainder_accumulation
#print axioms MathOS.MultiscaleEffectiveActions.wick_mass_requirement
#print axioms MathOS.MultiscaleEffectiveActions.gaussian_power_four
