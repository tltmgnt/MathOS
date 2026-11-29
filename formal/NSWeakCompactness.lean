import Mathlib

open scoped BigOperators

namespace MathOS.NSWeakCompactness

/-- Uniform dissipation bounds the omitted high-frequency energy. -/
theorem spatial_tail {ι : Type*} (s : Finset ι) (w a : ι → ℝ)
    (N : ℝ) (hN : 0 < N)
    (hw : ∀ i ∈ s, N^2 ≤ w i) (ha : ∀ i ∈ s, 0 ≤ a i) :
    (∑ i ∈ s, a i) ≤ (∑ i ∈ s, w i*a i)/N^2 := by
  apply (le_div_iff₀ (show 0 < N^2 by positivity)).2
  rw [mul_comm, Finset.mul_sum]
  exact Finset.sum_le_sum (fun i hi => mul_le_mul_of_nonneg_right (hw i hi) (ha i hi))

/-- The spatial and temporal approximation errors add to a strict tolerance. -/
theorem projection_error (S D e : ℝ) (he : 0 < e)
    (hs : S ≤ e^2/4) (hd : D ≤ e^2/4) : S+D < e^2 := by
  have hp : 0 < e^2 := by positivity
  linarith

/-- A scalar quadratic product difference splits into two linear errors. -/
theorem tensor_difference (a b c d : ℝ) :
    a*b-c*d = (a-c)*b+c*(b-d) := by ring

/-- A pair of uniform squared velocity bounds controls a squared sum. -/
theorem squared_sum (a b E : ℝ) (ha : a^2 ≤ E) (hb : b^2 ≤ E) :
    (a+b)^2 ≤ 4*E := by
  nlinarith [sq_nonneg (a-b)]

/-- A bounded multiplier preserves any established norm majorant. -/
theorem pressure_majorant (p F B : ℝ) (h : p ≤ F) (hB : F ≤ B) :
    p ≤ B := h.trans hB

end MathOS.NSWeakCompactness

#print axioms MathOS.NSWeakCompactness.spatial_tail
#print axioms MathOS.NSWeakCompactness.projection_error
#print axioms MathOS.NSWeakCompactness.tensor_difference
#print axioms MathOS.NSWeakCompactness.squared_sum
#print axioms MathOS.NSWeakCompactness.pressure_majorant
