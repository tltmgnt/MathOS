import Mathlib

/-! Spanning modulo a stable submodule, and completeness from word spanning.
The application to sparse operator polynomials still needs a verified
representation map and instantiation of the hypotheses. -/

namespace MathOS.OperatorQuotientAction

variable {K M N I : Type*} [Field K]
  [AddCommGroup M] [Module K M] [AddCommGroup N] [Module K N]

def word (T : I → M →ₗ[K] M) (x : M) : List I → M
  | [] => x
  | i :: is => T i (word T x is)

/-- Closure on normal forms and stability of the relation space lift
to arbitrary coordinate words. -/
theorem word_decomposition (T : I → M →ₗ[K] M) (A S : Submodule K M)
    (x : M) (origin : ∃ a ∈ A, ∃ r ∈ S, x = a + r)
    (stable : ∀ i a, a ∈ A → T i a ∈ A)
    (border : ∀ i r, r ∈ S → ∃ a ∈ A, ∃ s ∈ S, T i r = a + s)
    (w : List I) :
    ∃ a ∈ A, ∃ r ∈ S, word T x w = a + r := by
  induction w with
  | nil => exact origin
  | cons i is ih =>
      obtain ⟨a, ha, r, hr, he⟩ := ih
      obtain ⟨b, hb, s, hs, hb'⟩ := border i r hr
      refine ⟨T i a + b, A.add_mem (stable i a ha) hb, s, hs, ?_⟩
      change T i (word T x is) = T i a + b + s
      rw [he, map_add, hb', add_assoc]

/-- If coordinate words span the ambient module, the finite closure
hypotheses imply spanning modulo the relation submodule. -/
theorem sup_eq_top_of_words (T : I → M →ₗ[K] M) (A S : Submodule K M)
    (x : M) (origin : ∃ a ∈ A, ∃ r ∈ S, x = a + r)
    (stable : ∀ i a, a ∈ A → T i a ∈ A)
    (border : ∀ i r, r ∈ S → ∃ a ∈ A, ∃ s ∈ S, T i r = a + s)
    (spans : Submodule.span K {y : M | ∃ w : List I, y = word T x w} = ⊤) :
    A ⊔ S = ⊤ := by
  apply le_antisymm le_top
  rw [← spans]
  apply Submodule.span_le.mpr
  intro y hy
  obtain ⟨w, rfl⟩ := hy
  obtain ⟨a, ha, r, hr, he⟩ := word_decomposition T A S x origin stable border w
  rw [he]
  exact Submodule.mem_sup.mpr ⟨a, ha, r, hr, rfl⟩

/-- A sound relation space and an independent normal-form space
whose sum spans the ambient module identify the exact kernel. -/
theorem kernel_eq_of_sup (f : M →ₗ[K] N) (A S : Submodule K M)
    (sound : A ≤ LinearMap.ker f) (spans : A ⊔ S = ⊤)
    (independent : ∀ r ∈ S, f r = 0 → r = 0) : LinearMap.ker f = A := by
  apply le_antisymm _ sound
  intro y hy
  have hsup : y ∈ A ⊔ S := by rw [spans]; trivial
  obtain ⟨a, ha, r, hr, he⟩ := Submodule.mem_sup.mp hsup
  have hsound : ∀ ⦃z : M⦄, z ∈ A → z ∈ LinearMap.ker f := sound
  have hfa : f a = 0 := LinearMap.mem_ker.mp (hsound ha)
  have hfy : f y = 0 := LinearMap.mem_ker.mp hy
  have hfr : f r = 0 := by
    rw [← he, map_add, hfa, zero_add] at hfy
    exact hfy
  have hrz := independent r hr hfr
  rw [← he, hrz, add_zero]
  exact ha

end MathOS.OperatorQuotientAction

#print axioms MathOS.OperatorQuotientAction.word_decomposition
#print axioms MathOS.OperatorQuotientAction.sup_eq_top_of_words
#print axioms MathOS.OperatorQuotientAction.kernel_eq_of_sup
