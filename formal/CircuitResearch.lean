import Init

namespace MathOS.Circuit

def xorBit (a b : Bool) : Bool := if a then !b else b

theorem not_gate (a z : Bool) :
    ((a = true ∨ z = true) ∧ (a = false ∨ z = false)) ↔
    z = !a := by
  cases a <;> cases z <;> decide

theorem and_gate (a b z : Bool) :
    ((a = false ∨ b = false ∨ z = true) ∧
     (a = true ∨ z = false) ∧ (b = true ∨ z = false)) ↔
    z = (a && b) := by
  cases a <;> cases b <;> cases z <;> decide

theorem or_gate (a b z : Bool) :
    ((a = true ∨ b = true ∨ z = false) ∧
     (a = false ∨ z = true) ∧ (b = false ∨ z = true)) ↔
    z = (a || b) := by
  cases a <;> cases b <;> cases z <;> decide

theorem xor_gate (a b z : Bool) :
    ((a = true ∨ b = true ∨ z = false) ∧
     (a = true ∨ b = false ∨ z = true) ∧
     (a = false ∨ b = true ∨ z = true) ∧
     (a = false ∨ b = false ∨ z = false)) ↔
    z = xorBit a b := by
  cases a <;> cases b <;> cases z <;> decide

/-- A gate relation with a functional specification composes with two
    already specified input relations, independently of circuit size. -/
theorem compose_gate (P Q : Bool → Prop) (R : Bool → Bool → Bool → Prop)
    (a b z : Bool) (f : Bool → Bool → Bool)
    (hp : ∀ x, P x ↔ x = a) (hq : ∀ y, Q y ↔ y = b)
    (hr : ∀ x y w, R x y w ↔ w = f x y) :
    (∃ x y, P x ∧ Q y ∧ R x y z) ↔ z = f a b := by
  constructor
  · intro h
    rcases h with ⟨x, y, hx, hy, hz⟩
    have ex := (hp x).mp hx
    have ey := (hq y).mp hy
    subst x
    subst y
    exact (hr a b z).mp hz
  · intro h
    exact ⟨a, b, (hp a).mpr rfl, (hq b).mpr rfl, (hr a b z).mpr h⟩

/-- A refuted output-disagreement query implies pointwise equivalence. -/
theorem miter_equiv {α : Type} (f g : α → Bool) :
    (¬ ∃ x, f x ≠ g x) ↔ ∀ x, f x = g x := by
  constructor
  · intro h x
    by_cases e : f x = g x
    · exact e
    · exact False.elim (h ⟨x, e⟩)
  · intro h bad
    rcases bad with ⟨x, hx⟩
    exact hx (h x)

end MathOS.Circuit

#print axioms MathOS.Circuit.not_gate
#print axioms MathOS.Circuit.and_gate
#print axioms MathOS.Circuit.or_gate
#print axioms MathOS.Circuit.xor_gate
#print axioms MathOS.Circuit.compose_gate
#print axioms MathOS.Circuit.miter_equiv
