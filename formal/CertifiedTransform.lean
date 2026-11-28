import Init

namespace MathOS

/-- Two-bit parity, expressed without importing external algebra libraries. -/
def parity2 (x y : Bool) : Bool := if x then !y else y

theorem parity2_even_cnf (x y : Bool) :
    parity2 x y = false ↔
      ((x = true ∨ y = false) ∧ (x = false ∨ y = true)) := by
  cases x <;> cases y <;> simp [parity2]

theorem parity2_odd_cnf (x y : Bool) :
    parity2 x y = true ↔
      ((x = true ∨ y = true) ∧ (x = false ∨ y = false)) := by
  cases x <;> cases y <;> simp [parity2]

/-- Pointwise model equivalence composes without introducing assumptions. -/
theorem model_equiv_compose (α : Type) (p q r : α → Prop)
    (h₁ : ∀ a, p a ↔ q a) (h₂ : ∀ a, q a ↔ r a) :
    ∀ a, p a ↔ r a := by
  intro a
  exact (h₁ a).trans (h₂ a)

/-- An equivalent model set preserves entailment of an unchanged goal. -/
theorem model_equiv_entailment (α : Type) (p q g : α → Prop)
    (h : ∀ a, p a ↔ q a) :
    (∀ a, p a → g a) ↔ (∀ a, q a → g a) := by
  constructor
  · intro hp a hq
    exact hp a ((h a).mpr hq)
  · intro hq a hp
    exact hq a ((h a).mp hp)

end MathOS

#print axioms MathOS.parity2_even_cnf
#print axioms MathOS.parity2_odd_cnf
#print axioms MathOS.model_equiv_compose
#print axioms MathOS.model_equiv_entailment
