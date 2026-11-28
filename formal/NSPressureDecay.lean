import Mathlib

namespace MathOS.NSPressureDecay

/-- Algebraic pressure splitting preserves the Poisson defect. -/
theorem pressure_split (lapP lapA source : ℝ) (h : lapA = source) :
    lapP-lapA = lapP-source := by rw [h]

/-- The interior cutoff lower bound gives an unweighted energy estimate. -/
theorem interior_bound (A B w : ℝ) (hw : 0 < w)
    (h : w*A/2 ≤ B) : A ≤ 2*B/w := by
  apply (le_div_iff₀ hw).2
  nlinarith

/-- The invariant excess envelope propagates across one scale. -/
theorem decay_step (E K a q F r : ℝ)
    (hq : 0 ≤ q) (hr : 0 ≤ r)
    (hE : E ≤ K*r) (hK : q*K+F ≤ a*K) :
    q*E+F*r ≤ K*(a*r) := by
  have h1 := mul_le_mul_of_nonneg_left hE hq
  have h2 := mul_le_mul_of_nonneg_right hK hr
  nlinarith

/-- A full nonnegative scalar recurrence has a geometric envelope at every level. -/
theorem decay_all (E : ℕ → ℝ) (K a q F : ℝ)
    (ha : 0 ≤ a) (hq : 0 ≤ q)
    (h0 : E 0 ≤ K) (hK : q*K+F ≤ a*K)
    (hstep : ∀ n, E (n+1) ≤ q*E n+F*a^n) :
    ∀ n, E n ≤ K*a^n := by
  intro n
  induction n with
  | zero => simpa using h0
  | succ n ih =>
    have h := (hstep n).trans (decay_step (E n) K a q F (a^n)
      hq (pow_nonneg ha n) ih hK)
    rw [pow_succ]
    simpa [mul_comm a (a^n)] using h

/-- A parabolic cylinder of radius at most one has time diameter at most its radius. -/
theorem parabolic_diameter (r : ℝ) (h0 : 0 ≤ r) (h1 : r ≤ 1) :
    r^2 ≤ r := by
  nlinarith [mul_nonneg h0 (sub_nonneg.mpr h1)]

end MathOS.NSPressureDecay

#print axioms MathOS.NSPressureDecay.pressure_split
#print axioms MathOS.NSPressureDecay.interior_bound
#print axioms MathOS.NSPressureDecay.decay_step
#print axioms MathOS.NSPressureDecay.decay_all
#print axioms MathOS.NSPressureDecay.parabolic_diameter
