import Mathlib

open scoped BigOperators

namespace MathOS.NSNonlocalPressure

/-- A real double Riesz symbol has absolute value at most one. -/
theorem double_symbol (a b d : ℝ) (hd : 0 < d)
    (h : |a*b| ≤ d) : |-(a*b)/d| ≤ 1 := by
  rw [abs_div, abs_neg, abs_of_pos hd]
  exact (div_le_iff₀ hd).2 (by simpa using h)

/-- Multipliers of modulus at most one contract any finite weighted energy. -/
theorem multiplier_energy {ι : Type*} (s : Finset ι) (m w x : ι → ℝ)
    (hm : ∀ i ∈ s, (m i)^2 ≤ 1) (hw : ∀ i ∈ s, 0 ≤ w i) :
    (∑ i ∈ s, w i * (m i*x i)^2) ≤ ∑ i ∈ s, w i * (x i)^2 := by
  apply Finset.sum_le_sum
  intro i hi
  have h := mul_le_mul_of_nonneg_left (hm i hi)
    (mul_nonneg (hw i hi) (sq_nonneg (x i)))
  nlinarith

/-- Exact pressure Poisson inversion on a nonzero Fourier mode. -/
theorem poisson_mode (s d : ℝ) (hd : d ≠ 0) :
    (-d)*(-s/d) = s := by
  field_simp [hd] <;> ring

/-- The difference of two products telescopes into two errors. -/
theorem quadratic_difference (a b c d : ℝ) :
    a*b-c*d = (a-c)*b+c*(b-d) := by ring

/-- A uniform error majorant for two quadratic factors. -/
theorem pressure_error (a b e U : ℝ)
    (ha : |a| ≤ U) (hb : |b| ≤ U)
    (he : |a-b| ≤ e) :
    |a*a-b*b| ≤ 2*U*e := by
  rw [show a*a-b*b = (a-b)*(a+b) by ring, abs_mul]
  have hsum : |a+b| ≤ 2*U := by
    have h := abs_add a b
    linarith
  have hU : 0 ≤ 2*U := by linarith [abs_nonneg a]
  calc
    |a-b| * |a+b| ≤ |a-b| * (2*U) :=
      mul_le_mul_of_nonneg_left hsum (abs_nonneg _)
    _ ≤ e*(2*U) := mul_le_mul_of_nonneg_right he hU
    _ = 2*U*e := by ring

end MathOS.NSNonlocalPressure

#print axioms MathOS.NSNonlocalPressure.double_symbol
#print axioms MathOS.NSNonlocalPressure.multiplier_energy
#print axioms MathOS.NSNonlocalPressure.poisson_mode
#print axioms MathOS.NSNonlocalPressure.quadratic_difference
#print axioms MathOS.NSNonlocalPressure.pressure_error
