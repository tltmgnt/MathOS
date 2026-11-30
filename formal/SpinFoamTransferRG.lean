import Mathlib

namespace MathOS.SpinFoamTransferRG

theorem projector_idempotent {R : Type*} [Monoid R] (p : R)
    (h : p*p = p) : p*p*p = p := by rw [h, h]

theorem fusion_weight (a b : ℝ) (ha : 0 < a+1) (hb : 0 < b+1) :
    0 < (a+1)*(b+1) := mul_pos ha hb

theorem dimension_damping (a n : ℝ) (ha : 0 ≤ a) (hn : 1 ≤ n) :
    a/(n+1)^2 ≤ a/4 := by
  have h : 4 ≤ (n+1)^2 := by nlinarith [sq_nonneg (n-1)]
  have hp : 0 < (n+1)^2 := by linarith
  apply (div_le_iff₀ hp).2
  have hh := mul_le_mul_of_nonneg_left h (show 0 ≤ a/4 by positivity)
  nlinarith

theorem support_damping (q : ℝ) (hq : 0 ≤ q) (h1 : q ≤ 1)
    (g k : ℕ) (h : g ≤ k) : q^k ≤ q^g := by
  obtain ⟨n, rfl⟩ := Nat.exists_eq_add_of_le h
  rw [pow_add]
  have hn : q^n ≤ 1 := pow_le_one₀ hq h1
  simpa using mul_le_mul_of_nonneg_left hn (pow_nonneg hq g)

theorem ratio_bound (x y l h : ℝ) (hl : 0 < l) (hy : l ≤ y)
    (hx : x ≤ h) (hh : 0 ≤ h) : x/y ≤ h/l := by
  have hy' : 0 < y := lt_of_lt_of_le hl hy
  calc
    x/y ≤ h/y := div_le_div_of_nonneg_right hx hy'.le
    _ ≤ h/l := by
      apply (div_le_div_iff₀ hy' hl).2
      exact mul_le_mul_of_nonneg_left hy hh

theorem log_gap_linear (r : ℝ) (hr : 0 < r) :
    1-r ≤ -Real.log r := by
  have h := Real.log_le_sub_one_of_pos hr
  linarith

theorem target_ratio (r a m : ℝ) (hr : 0 < r) (ha : 0 < a)
    (h : r ≤ Real.exp (-a*m)) : m ≤ -Real.log r/a := by
  have hh := Real.log_le_log hr h
  rw [Real.log_exp] at hh
  apply (le_div_iff₀ ha).2
  nlinarith

end MathOS.SpinFoamTransferRG

#print axioms MathOS.SpinFoamTransferRG.projector_idempotent
#print axioms MathOS.SpinFoamTransferRG.fusion_weight
#print axioms MathOS.SpinFoamTransferRG.dimension_damping
#print axioms MathOS.SpinFoamTransferRG.support_damping
#print axioms MathOS.SpinFoamTransferRG.ratio_bound
#print axioms MathOS.SpinFoamTransferRG.log_gap_linear
#print axioms MathOS.SpinFoamTransferRG.target_ratio
