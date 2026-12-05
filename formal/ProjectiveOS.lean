import Mathlib

namespace MathOS.ProjectiveOS

/-- Summing a joint law over one coordinate preserves total mass. -/
theorem marginal_mass {I J : Type*} (s : Finset I) (t : Finset J)
    (p : I → J → ℚ) :
    (∑ i ∈ s, ∑ j ∈ t, p i j) = ∑ j ∈ t, ∑ i ∈ s, p i j :=
  Finset.sum_comm

/-- Multiplying by a normalized transition row preserves mass. -/
theorem markov_marginal {I : Type*} (s : Finset I) (p : I → ℚ)
    (a : ℚ) (h : ∑ i ∈ s, p i = 1) :
    ∑ i ∈ s, a * p i = a := by
  rw [← Finset.mul_sum, h, mul_one]

/-- Compact containment via a scalar probability budget. -/
theorem probability_budget (m R e p : ℝ) (hR : 0 < R)
    (hm : m ≤ e * R) (hp : p * R ≤ m) : p ≤ e := by
  exact le_of_mul_le_mul_right (hp.trans hm) hR

/-- The negative Sobolev tail weight estimate. -/
theorem negative_weight (a b w : ℝ) (hw : 0 < w)
    (h : w * b ≤ a) : b ≤ a/w := by
  apply (le_div_iff₀ hw).2
  simpa [mul_comm] using h

/-- Nonnegative quadratic forms remain nonnegative under real limits. -/
theorem positive_limit (u : ℕ → ℝ) (x : ℝ)
    (hu : ∀ n, 0 ≤ u n) (h : Filter.Tendsto u Filter.atTop (nhds x)) :
    0 ≤ x := le_of_tendsto_of_tendsto' tendsto_const_nhds h hu

/-- A shared upper spectral bound passes to convergent forms. -/
theorem gap_limit (u v : ℕ → ℝ) (a b r : ℝ)
    (hu : Filter.Tendsto u Filter.atTop (nhds a))
    (hv : Filter.Tendsto v Filter.atTop (nhds b))
    (h : ∀ n, u n ≤ r * v n) :
    a ≤ r * b :=
  le_of_tendsto_of_tendsto' hu (tendsto_const_nhds.mul hv) h

/-- Domination kills null vectors in the reflection quotient. -/
theorem null_domination (g h r : ℝ) (hg : g=0) (hh : 0 ≤ h)
    (hd : h ≤ r*g) : h=0 := by
  rw [hg, mul_zero] at hd
  exact le_antisymm hd hh

/-- Uniform rate strictly below one implies a positive gap lower bound. -/
theorem physical_gap (r step : ℝ) (hr : r < 1) (hs : 0 < step) :
    0 < (1-r)/step := div_pos (sub_pos.mpr hr) hs

end MathOS.ProjectiveOS

#print axioms MathOS.ProjectiveOS.marginal_mass
#print axioms MathOS.ProjectiveOS.markov_marginal
#print axioms MathOS.ProjectiveOS.probability_budget
#print axioms MathOS.ProjectiveOS.negative_weight
#print axioms MathOS.ProjectiveOS.positive_limit
#print axioms MathOS.ProjectiveOS.gap_limit
#print axioms MathOS.ProjectiveOS.null_domination
#print axioms MathOS.ProjectiveOS.physical_gap
