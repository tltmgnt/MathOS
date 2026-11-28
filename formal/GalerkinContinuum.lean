import Mathlib

open scoped BigOperators

namespace MathOS.GalerkinContinuum

/-- Submultiplicativity of the Fourier weight base. -/
theorem weight_base (a b c : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hc : c ≤ a+b) : 1+c ≤ (1+a)*(1+b) := by
  nlinarith [mul_nonneg ha hb]

/-- A uniform contraction comparison turns a truncation tail into an error bound. -/
theorem contraction_comparison (e tail q : ℝ)
    (hq : q < 1) (h : e ≤ tail + q*e) :
    e ≤ tail / (1-q) := by
  apply (le_div_iff₀ (sub_pos.mpr hq)).2
  nlinarith

/-- Weighted tail estimates for every finite subset, with no size restriction. -/
theorem weighted_tail {ι : Type*} (s : Finset ι) (w a : ι → ℝ)
    (c : ℝ) (hw : ∀ i ∈ s, c ≤ w i) (ha : ∀ i ∈ s, 0 ≤ a i) :
    c * (∑ i ∈ s, a i) ≤ ∑ i ∈ s, w i * a i := by
  rw [Finset.mul_sum]
  exact Finset.sum_le_sum (fun i hi => mul_le_mul_of_nonneg_right (hw i hi) (ha i hi))

/-- The checked rational squared smoothing condition bounds the square root. -/
theorem smoothing_bound (H T nu : ℝ) (hH : 0 ≤ H) (hT : 0 ≤ T)
    (hn : 0 < nu) (h : 36*T ≤ H^2*nu) :
    6 * Real.sqrt (T/nu) ≤ H := by
  have hs : (Real.sqrt (T/nu))^2 = T/nu :=
    Real.sq_sqrt (div_nonneg hT hn.le)
  have hd : 36*(T/nu) ≤ H^2 := by
    rw [← mul_div_assoc]
    exact (div_le_iff₀ hn).2 h
  have hnon : 0 ≤ Real.sqrt (T/nu) := Real.sqrt_nonneg _
  by_contra! he
  nlinarith [mul_pos (sub_pos.mpr he) (show 0 < 6 * Real.sqrt (T/nu) + H by linarith)]

/-- A defect and an invariant-ball perturbation bound imply the radius estimate. -/
theorem ball_bound (D H V R : ℝ)
    (h : D + H*(2*V+R)*R ≤ R) :
    D + H*(V+R)*R + H*V*R ≤ R := by
  nlinarith

end MathOS.GalerkinContinuum

#print axioms MathOS.GalerkinContinuum.weight_base
#print axioms MathOS.GalerkinContinuum.contraction_comparison
#print axioms MathOS.GalerkinContinuum.weighted_tail
#print axioms MathOS.GalerkinContinuum.smoothing_bound
#print axioms MathOS.GalerkinContinuum.ball_bound
