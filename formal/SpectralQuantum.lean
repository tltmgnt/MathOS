import Mathlib

namespace MathOS.SpectralQuantum

/-- The inverse multiplier bound on a positive spectral half-line. -/
theorem resolvent_bound (a b s : ℝ) (ha : 0 ≤ a) (hs : 0 < s)
    (h : a ≤ b) : 1/(s+b) ≤ 1/(s+a) := by
  have hp : 0 < s+a := by linarith
  have hq : 0 < s+b := by linarith
  apply (div_le_div_iff₀ hq hp).2
  linarith

/-- Positive diagonal entries give a positive weighted quadratic sum. -/
theorem spectral_quadratic {I : Type*} (S : Finset I) (w x : I → ℝ)
    (d : ℝ) (h : ∀ i ∈ S, d ≤ w i) :
    d*(∑ i ∈ S, x i^2) ≤ ∑ i ∈ S, w i*x i^2 := by
  rw [Finset.mul_sum]
  exact Finset.sum_le_sum (fun i hi => mul_le_mul_of_nonneg_right (h i hi) (sq_nonneg _))

/-- Transfer contraction gives a positive discrete-time gap lower bound. -/
theorem transfer_gap_positive (r h : ℝ) (hr : r < 1) (hh : 0 < h) :
    0 < (1-r)/h := div_pos (sub_pos.mpr hr) hh

/-- Logarithmic Hamiltonian gap bound, via Mathlib's log inequality. -/
theorem logarithmic_gap (r : ℝ) (hr : 0 < r) :
    1-r ≤ -Real.log r := by
  have h := Real.log_le_sub_one_of_pos hr
  linarith

/-- Positive time leads to a geometric heat-trace denominator bound. -/
theorem heat_tail_factor (x q : ℝ) (hx : 0 < x)
    (hq : q ≤ 1/(1+x)) :
    1-q ≥ x/(1+x) := by
  have h : 0 < 1+x := by linarith
  have h₁ : q*(1+x) ≤ 1 := (le_div_iff₀ h).mp hq
  apply (div_le_iff₀ h).2
  nlinarith

/-- A reflection Gram quadratic form written as a sum of squares is positive. -/
theorem gram_positive {I : Type*} (S : Finset I) (x : I → ℝ) :
    0 ≤ ∑ i ∈ S, x i^2 :=
  Finset.sum_nonneg (fun i _ => sq_nonneg (x i))

/-- Norm-zero vectors remain null under a bounded left action. -/
theorem quotient_null (x y q : ℝ) (hy : 0 ≤ y)
    (hx : x=0) (h : y ≤ q^2*x) : y=0 := by
  rw [hx, mul_zero] at h
  exact le_antisymm h hy

/-- Actual bounded-operator composition respects the operator norm. -/
theorem bounded_action {E F : Type*} [NormedAddCommGroup E]
    [NormedAddCommGroup F] [NormedSpace ℝ E] [NormedSpace ℝ F]
    (A : E →L[ℝ] F) (x : E) : ‖A x‖ ≤ ‖A‖ * ‖x‖ :=
  A.le_opNorm x

end MathOS.SpectralQuantum

#print axioms MathOS.SpectralQuantum.resolvent_bound
#print axioms MathOS.SpectralQuantum.spectral_quadratic
#print axioms MathOS.SpectralQuantum.transfer_gap_positive
#print axioms MathOS.SpectralQuantum.logarithmic_gap
#print axioms MathOS.SpectralQuantum.heat_tail_factor
#print axioms MathOS.SpectralQuantum.gram_positive
#print axioms MathOS.SpectralQuantum.quotient_null
#print axioms MathOS.SpectralQuantum.bounded_action
