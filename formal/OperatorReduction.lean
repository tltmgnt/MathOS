import Mathlib

/-! Abstract linear-algebra obligations for operator-ideal completeness.

The Python certificate checker is not refined to these hypotheses yet.
For the intended application M is the rational operator ring, A is the
underlying submodule of the generated ideal, S is the standard-monomial
span, and f is evaluation of the operator on the supplied polynomial.
-/

namespace MathOS.OperatorReduction

variable {K M N : Type*} [Field K]
  [AddCommGroup M] [Module K M] [AddCommGroup N] [Module K N]

/-- A sound decomposition reduces kernel membership to a zero remainder. -/
theorem remainder_zero_iff
    (f : M →ₗ[K] N) (A S : Submodule K M)
    (sound : A ≤ LinearMap.ker f)
    (independent : ∀ r ∈ S, f r = 0 → r = 0)
    {x a r : M} (ha : a ∈ A) (hr : r ∈ S) (hx : x = a + r) :
    f x = 0 ↔ r = 0 := by
  have hfa : f a = 0 := LinearMap.mem_ker.mp (sound ha)
  have heq : f x = f r := by
    rw [hx, map_add, hfa, zero_add]
  constructor
  · intro h
    exact independent r hr (heq.symm.trans h)
  · intro h
    rw [heq, h, map_zero]

/-- Soundness, spanning and independence suffice for kernel completeness. -/
theorem kernel_eq_of_normal_forms
    (f : M →ₗ[K] N) (A S : Submodule K M)
    (sound : A ≤ LinearMap.ker f)
    (spanning : ∀ x : M, ∃ a ∈ A, ∃ r ∈ S, x = a + r)
    (independent : ∀ r ∈ S, f r = 0 → r = 0) :
    LinearMap.ker f = A := by
  apply le_antisymm _ sound
  intro x hx
  obtain ⟨a, ha, r, hr, heq⟩ := spanning x
  have hfx : f x = 0 := LinearMap.mem_ker.mp hx
  have hz := (remainder_zero_iff f A S sound independent ha hr heq).mp hfx
  rw [heq, hz, add_zero]
  exact ha

/-- Any two sound normal forms of the same element have equal remainders. -/
theorem unique_remainder
    (f : M →ₗ[K] N) (A S : Submodule K M)
    (sound : A ≤ LinearMap.ker f)
    (independent : ∀ r ∈ S, f r = 0 → r = 0)
    {x a b r s : M}
    (ha : a ∈ A) (hb : b ∈ A) (hr : r ∈ S) (hs : s ∈ S)
    (h₁ : x = a + r) (h₂ : x = b + s) :
    r = s := by
  have hfa : f a = 0 := LinearMap.mem_ker.mp (sound ha)
  have hfb : f b = 0 := LinearMap.mem_ker.mp (sound hb)
  have hfr : f x = f r := by rw [h₁, map_add, hfa, zero_add]
  have hfs : f x = f s := by rw [h₂, map_add, hfb, zero_add]
  have hz : f (r - s) = 0 := by
    rw [map_sub, hfr.symm.trans hfs, sub_self]
  exact sub_eq_zero.mp (independent (r - s) (S.sub_mem hr hs) hz)

#print axioms remainder_zero_iff
#print axioms kernel_eq_of_normal_forms
#print axioms unique_remainder

end MathOS.OperatorReduction
