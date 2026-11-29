import Mathlib

namespace MathOS.InteractingUniversality

theorem wick_change (x v w : ℝ) :
    x^4-6*v*x^2+3*v^2 =
      (x^4-6*w*x^2+3*w^2)+6*(w-v)*(x^2-w)+3*(w-v)^2 := by ring

theorem wick_lower (x v : ℝ) :
    -6*v^2 ≤ x^4-6*v*x^2+3*v^2 := by
  nlinarith [sq_nonneg (x^2-3*v)]

theorem low_mode_no_alias (k n s : ℤ) (hk : 0 ≤ k)
    (hn : 4*k < n) (hs : |s| ≤ 4*k) (hd : n ∣ s) :
    s = 0 := by
  obtain ⟨m, hm⟩ := hd
  by_contra h
  have hm0 : m ≠ 0 := by
    intro hz
    apply h
    simp [hm, hz]
  have hm1 : 1 ≤ |m| := by
    have hp : 0 < |m| := abs_pos.mpr hm0
    omega
  have hn0 : 0 ≤ n := by omega
  have hb : n ≤ n*|m| := by
    simpa using mul_le_mul_of_nonneg_left hm1 hn0
  rw [hm, abs_mul, abs_of_nonneg hn0] at hs
  omega

theorem fourth_power_difference (x y : ℝ) :
    x^4-y^4=(x-y)*(x^3+x^2*y+x*y^2+y^3) := by ring

theorem dyadic_ratio : (5/6 : ℚ) ≤ (11/12)^2 := by norm_num

theorem normalization_difference (a b z w : ℝ) (hz : z ≠ 0) (hw : w ≠ 0) :
    a/z-b/w=(a-b)/z+b*(w-z)/(z*w) := by
  field_simp [hz, hw] <;> ring

end MathOS.InteractingUniversality

#print axioms MathOS.InteractingUniversality.wick_change
#print axioms MathOS.InteractingUniversality.wick_lower
#print axioms MathOS.InteractingUniversality.low_mode_no_alias
#print axioms MathOS.InteractingUniversality.fourth_power_difference
#print axioms MathOS.InteractingUniversality.dyadic_ratio
#print axioms MathOS.InteractingUniversality.normalization_difference
