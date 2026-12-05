import Mathlib

namespace MathOS.ParameterRealQE

/-- On an interval of monotonicity, equal positive endpoint signs
    force positivity between the endpoints. -/
theorem monotone_positive (f : ℝ → ℝ) (hf : Monotone f)
    (l x : ℝ) (hl : l ≤ x) (hp : 0 < f l) : 0 < f x :=
  hp.trans_le (hf hl)

/-- The zero set of a monotone function is order-convex. -/
theorem monotone_zero_between (f : ℝ → ℝ) (hf : Monotone f)
    (l x r : ℝ) (hl : l ≤ x) (hr : x ≤ r)
    (h0 : f l=0) (h1 : f r=0) : f x=0 := by
  have hL := hf hl
  have hR := hf hr
  rw [h0] at hL
  rw [h1] at hR
  exact le_antisymm hR hL

/-- Parameter cells with an exact covering partition produce an equivalent
    disjunction of the true cells. -/
theorem extract_region {ι α : Type*} (C : ι → α → Prop)
    (P : α → Prop) (T : ι → Prop)
    (cover : ∀ x, ∃ i, C i x)
    (sound : ∀ i x, C i x → (P x ↔ T i)) (x : α) :
    P x ↔ ∃ i, C i x ∧ T i := by
  constructor
  · intro h
    obtain ⟨i,hi⟩ := cover x
    exact ⟨i,hi,(sound i x hi).mp h⟩
  · rintro ⟨i,hi,ht⟩
    exact (sound i x hi).mpr ht

/-- A selected witness certifies an existential move. -/
theorem existential_choice {α β : Type*} (P : α → β → Prop)
    (x : α) (y : β) (h : P x y) : ∃ z, P x z :=
  ⟨y,h⟩

/-- A selected failure refutes a universal move. -/
theorem universal_counterchoice {α β : Type*} (P : α → β → Prop)
    (x : α) (y : β) (h : ¬ P x y) : ¬ ∀ z, P x z := by
  intro hall
  exact h (hall y)

/-- Composing two pointwise equivalences preserves specialization. -/
theorem specialize_equivalence (P Q R : Prop) (h : P ↔ Q) (h' : Q ↔ R) :
    P ↔ R := h.trans h'

end MathOS.ParameterRealQE

#print axioms MathOS.ParameterRealQE.monotone_positive
#print axioms MathOS.ParameterRealQE.monotone_zero_between
#print axioms MathOS.ParameterRealQE.extract_region
#print axioms MathOS.ParameterRealQE.existential_choice
#print axioms MathOS.ParameterRealQE.universal_counterchoice
#print axioms MathOS.ParameterRealQE.specialize_equivalence
