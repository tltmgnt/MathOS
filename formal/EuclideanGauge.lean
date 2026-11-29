import Mathlib

namespace MathOS.EuclideanGauge

/-- A two-point sign distribution is normalized. -/
theorem sign_normalization (r : ℚ) :
    (1+r)/2+(1-r)/2=1 := by ring

/-- The sign expectation is its correlation parameter. -/
theorem sign_mean (r : ℚ) :
    (1+r)/2-(1-r)/2=r := by ring

/-- Exact semigroup decimation for integer time steps. -/
theorem decimation (r : ℝ) (m n : ℕ) :
    (r^m)^n=r^(m*n) := (pow_mul r m n).symm

/-- A product perturbation propagates additively for bounded factors. -/
theorem covariance_product (a b c d e f : ℝ)
    (ha : |a| ≤ 1) (hd : |d| ≤ 1)
    (he : |a-c| ≤ e) (hf : |b-d| ≤ f) :
    |a*b-c*d| ≤ e+f := by
  have h₁ : |a*(b-d)| ≤ f := by
    rw [abs_mul]
    calc
      |a| * |b-d| ≤ 1*|b-d| := mul_le_mul_of_nonneg_right ha (abs_nonneg _)
      _ ≤ f := by simpa using hf
  have h₂ : |(a-c)*d| ≤ e := by
    rw [abs_mul]
    calc
      |a-c| * |d| ≤ |a-c| * 1 := mul_le_mul_of_nonneg_left hd (abs_nonneg _)
      _ ≤ e := by simpa using he
  calc
    |a*b-c*d| = |a*(b-d)+(a-c)*d| := by rw [show a*b-c*d = a*(b-d)+(a-c)*d by ring]
    _ ≤ |a*(b-d)|+|(a-c)*d| := abs_add _ _
    _ ≤ e+f := by linarith

/-- The physical logarithmic gap is bounded below by the mass. -/
theorem physical_gap (m h : ℝ) (hh : 0 < h) (hr : 0 < 1-m*h) :
    m ≤ -Real.log (1-m*h)/h := by
  have hl := Real.log_le_sub_one_of_pos hr
  apply (le_div_iff₀ hh).2
  linarith

/-- Reflected conditional expectations give nonnegative square sums. -/
theorem reflection_square {I : Type*} (S : Finset I) (w f : I → ℝ)
    (hw : ∀ i ∈ S, 0 ≤ w i) :
    0 ≤ ∑ i ∈ S, w i*(f i)^2 :=
  Finset.sum_nonneg (fun i hi => mul_nonneg (hw i hi) (sq_nonneg _))

/-- Gauge signs cancel at an internal vertex. -/
theorem gauge_cancel (a b g : ℚ) (hg : g*g=1) :
    (a*g)*(g*b)=a*b := by
  calc
    (a*g)*(g*b)=a*(g*g)*b := by ring
    _=a*b := by rw [hg, mul_one]

end MathOS.EuclideanGauge

#print axioms MathOS.EuclideanGauge.sign_normalization
#print axioms MathOS.EuclideanGauge.sign_mean
#print axioms MathOS.EuclideanGauge.decimation
#print axioms MathOS.EuclideanGauge.covariance_product
#print axioms MathOS.EuclideanGauge.physical_gap
#print axioms MathOS.EuclideanGauge.reflection_square
#print axioms MathOS.EuclideanGauge.gauge_cancel
