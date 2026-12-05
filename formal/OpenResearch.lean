import Init

namespace MathOS.OpenResearch

universe u

/-- Arbitrary finite length and arbitrary mathematical universe. -/
theorem chain_equiv {α : Type u} (P : Nat → α → Prop)
    (h : ∀ i a, P i a ↔ P (i+1) a) (n : Nat) :
    ∀ a, P 0 a ↔ P n a := by
  induction n with
  | zero => intro a; exact Iff.rfl
  | succ n ih =>
    intro a
    exact (ih a).trans (h n a)

/-- Entailment is invariant along an arbitrary finite equivalence chain. -/
theorem chain_entailment {α : Type u} (P : Nat → α → Prop)
    (h : ∀ i a, P i a ↔ P (i+1) a) (n : Nat) (G : α → Prop) :
    (∀ a, P 0 a → G a) ↔ (∀ a, P n a → G a) := by
  constructor
  · intro hp a ha
    exact hp a ((chain_equiv P h n a).mpr ha)
  · intro hp a ha
    exact hp a ((chain_equiv P h n a).mp ha)

def xorBit (a b : Bool) : Bool := if a then !b else b

/-- The four gate clauses define exactly a Boolean XOR. -/
theorem xor_gate (a b z : Bool) :
    ((a = true ∨ b = true ∨ z = false) ∧
     (a = true ∨ b = false ∨ z = true) ∧
     (a = false ∨ b = true ∨ z = true) ∧
     (a = false ∨ b = false ∨ z = false)) ↔ z = xorBit a b := by
  cases a <;> cases b <;> cases z <;> simp [xorBit]

def parity : List Bool → Bool
  | [] => false
  | a :: rest => xorBit a (parity rest)

/-- Recursive gate semantics, with existential intermediate outputs. -/
def gateChain : List Bool → Bool → Prop
  | [], z => z = false
  | a :: rest, z => ∃ w, gateChain rest w ∧ z = xorBit a w

theorem gate_chain_correct (xs : List Bool) (z : Bool) :
    gateChain xs z ↔ z = parity xs := by
  induction xs generalizing z with
  | nil => rfl
  | cons a rest ih =>
    constructor
    · intro h
      rcases h with ⟨w, hw, hz⟩
      have he := (ih w).mp hw
      change z = xorBit a (parity rest)
      rw [he] at hz
      exact hz
    · intro h
      exact ⟨parity rest, (ih (parity rest)).mpr rfl, h⟩

end MathOS.OpenResearch

#print axioms MathOS.OpenResearch.chain_equiv
#print axioms MathOS.OpenResearch.chain_entailment
#print axioms MathOS.OpenResearch.xor_gate
#print axioms MathOS.OpenResearch.gate_chain_correct
