import Mathlib

namespace MathOS.HodgeResearch

/-- The image of a differential lies in the next kernel. -/
theorem boundaries_are_cycles {V W X : Type*}
    [AddCommGroup V] [Module ℚ V]
    [AddCommGroup W] [Module ℚ W]
    [AddCommGroup X] [Module ℚ X]
    (d₁ : V →ₗ[ℚ] W) (d₂ : W →ₗ[ℚ] X)
    (h : ∀ x, d₂ (d₁ x) = 0) :
    LinearMap.range d₁ ≤ LinearMap.ker d₂ := by
  intro x hx
  rcases hx with ⟨y, rfl⟩
  exact LinearMap.mem_ker.mpr (h y)

/-- A nonnegative energy sum vanishes only when both terms vanish. -/
theorem zero_energy (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (h : a + b = 0) : a = 0 ∧ b = 0 := by
  constructor <;> linarith

/-- A harmonic representative in the image of the incoming differential
    is zero when the adjoint pairing gives zero squared norm. -/
theorem harmonic_boundary_zero {V : Type*} [NormedAddCommGroup V]
    (v : V) (h : ‖v‖ ^ 2 = 0) : v = 0 := by
  have hmul : ‖v‖ * ‖v‖ = 0 := by
    simpa only [pow_two] using h
  have hn : ‖v‖ = 0 := (mul_eq_zero.mp hmul).elim id id
  exact norm_eq_zero.mp hn

/-- Algebraic provenance is preserved by polynomial combinations.
    This is an abstract ideal law, not a formalized Buchberger algorithm. -/
theorem combination_mem {R : Type*} [CommRing R]
    (I : Ideal R) (f g a b : R) (hf : f ∈ I) (hg : g ∈ I) :
    a*f+b*g ∈ I :=
  I.add_mem (I.mul_mem_left a hf) (I.mul_mem_left b hg)

end MathOS.HodgeResearch

#print axioms MathOS.HodgeResearch.boundaries_are_cycles
#print axioms MathOS.HodgeResearch.zero_energy
#print axioms MathOS.HodgeResearch.harmonic_boundary_zero
#print axioms MathOS.HodgeResearch.combination_mem
