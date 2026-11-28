import Mathlib

namespace MathOS.GeometricCompactness

/-- Diameter discrepancy is bounded by any distortion controlling all pairs. -/
theorem distortion_triangle (a b c e f : ℝ)
    (h₁ : |a-b| ≤ e) (h₂ : |b-c| ≤ f) : |a-c| ≤ e+f := by
  calc
    |a-c| = |(a-b)+(b-c)| := by congr 1; ring
    _ ≤ |a-b|+|b-c| := abs_add _ _
    _ ≤ e+f := add_le_add h₁ h₂

/-- Common-coordinate comparison uses the reverse triangle inequality. -/
theorem norm_distortion {V : Type*} [SeminormedAddCommGroup V] (x y : V) :
    |‖x‖-‖y‖| ≤ ‖x-y‖ := by
  exact abs_norm_sub_norm_le x y

/-- Squared nearest-lattice witness in one dimension. -/
theorem nearest_lift (x L : ℝ) (hL : 0 ≤ L) (hx : |x| ≤ L/2) :
    x^2 ≤ (x-L)^2 ∧ x^2 ≤ (x+L)^2 := by
  have h := abs_le.mp hx
  constructor
  · nlinarith [mul_nonneg hL (show 0 ≤ L-2*x by linarith)]
  · nlinarith [mul_nonneg hL (show 0 ≤ L+2*x by linarith)]

/-- A scale bounded below by 2 lam τ gives a normalized curvature bound. -/
theorem normalized_curvature (s lam τ : ℝ) (hl : 0 < lam) (ht : 0 < τ)
    (hs : 2*lam*τ ≤ s) : τ/s ≤ 1/(2*lam) := by
  have hp : 0 < 2*lam := by positivity
  have hq : 0 < s := lt_of_lt_of_le (by positivity) hs
  apply (div_le_div_iff₀ hq hp).2
  simpa [mul_comm, mul_left_comm, mul_assoc] using hs

/-- Critical four-dimensional curvature scaling cancels exactly. -/
theorem critical_scaling (s E : ℝ) (h : s ≠ 0) :
    s^4*(E/s^4)=E := by
  field_simp

/-- A Lipschitz error bound vanishes with the concentration scale. -/
theorem concentration_bound (L E s e : ℝ) (h : L*s*E ≤ e/2)
    (he : 0 < e) : L*s*E < e := by linarith

/-- Any pointwise test error bounded by c on a finite positive mass
sum has integrated error bounded by c times its total mass. -/
theorem finite_mass_bound {ι : Type*} (S : Finset ι) (w f : ι → ℝ) (c : ℝ)
    (hw : ∀ i ∈ S, 0 ≤ w i) (hf : ∀ i ∈ S, |f i| ≤ c) :
    ∑ i ∈ S, w i*|f i| ≤ c*(∑ i ∈ S, w i) := by
  rw [Finset.mul_sum]
  apply Finset.sum_le_sum
  intro i hi
  calc
    w i*|f i| ≤ w i*c := mul_le_mul_of_nonneg_left (hf i hi) (hw i hi)
    _ = c*w i := mul_comm _ _

end MathOS.GeometricCompactness

#print axioms MathOS.GeometricCompactness.distortion_triangle
#print axioms MathOS.GeometricCompactness.norm_distortion
#print axioms MathOS.GeometricCompactness.nearest_lift
#print axioms MathOS.GeometricCompactness.normalized_curvature
#print axioms MathOS.GeometricCompactness.critical_scaling
#print axioms MathOS.GeometricCompactness.concentration_bound
#print axioms MathOS.GeometricCompactness.finite_mass_bound
