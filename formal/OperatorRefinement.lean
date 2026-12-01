import Mathlib

/-! Concrete forward differences and algebraic division-step contracts.

These lemmas formalize the mathematical action and transition identities.
They do not certify the implementation of the sparse Python data structures.
-/

namespace MathOS.OperatorRefinement

variable {ι : Type*}

def translate (h : ι → ℕ) (p : (ι → ℕ) → ℚ) : (ι → ℕ) → ℚ :=
  fun x => p (x + h)

def delta (h : ι → ℕ) (p : (ι → ℕ) → ℚ) : (ι → ℕ) → ℚ :=
  fun x => p (x + h) - p x

theorem translate_comp (a b : ι → ℕ) (p : (ι → ℕ) → ℚ) :
    translate a (translate b p) = translate (a + b) p := by
  funext x
  simp only [translate, add_assoc]

theorem delta_commute (a b : ι → ℕ) (p : (ι → ℕ) → ℚ) :
    delta a (delta b p) = delta b (delta a p) := by
  funext x
  change p (x + a + b) - p (x + a) - (p (x + b) - p x) =
    p (x + b + a) - p (x + b) - (p (x + a) - p x)
  rw [show x + a + b = x + b + a by ac_rfl]
  ring

theorem delta_add (h : ι → ℕ) (p q : (ι → ℕ) → ℚ) :
    delta h (fun x => p x + q x) =
      (fun x => delta h p x + delta h q x) := by
  funext x
  simp only [delta]
  ring

theorem delta_scale (h : ι → ℕ) (c : ℚ) (p : (ι → ℕ) → ℚ) :
    delta h (fun x => c * p x) = (fun x => c * delta h p x) := by
  funext x
  simp only [delta]
  ring

theorem delta_zero_of_zero (h : ι → ℕ) (p : (ι → ℕ) → ℚ)
    (hp : ∀ x, p x = 0) : delta h p = fun _ => 0 := by
  funext x
  simp [delta, hp]

section Division

variable {R : Type*} [CommRing R]

/-- The accumulated quotient contribution plus pending and remainder is
preserved when a multiple of one generator is removed. -/
theorem subtract_generator (a u r q g : R) :
    a + u + r = (a + q*g) + (u - q*g) + r := by ring

/-- Moving an irreducible monomial to the remainder preserves the same sum. -/
theorem move_to_remainder (a u r t : R) :
    a + u + r = a + (u - t) + (r + t) := by ring

/-- An ordered trace carries a transition certificate for every edge. -/
def ValidTrace (step : R → R → Prop) : R → List R → Prop
  | _, [] => True
  | a, b :: bs => step a b ∧ ValidTrace step b bs

/-- Induction lifts single-step conservation to every state in the trace. -/
theorem trace_preserves (step : R → R → Prop)
    (conserves : ∀ a b, step a b → a = b)
    (initial : R) (states : List R) (h : ValidTrace step initial states) :
    ∀ last ∈ states, last = initial := by
  induction states generalizing initial with
  | nil => simp
  | cons b bs ih =>
      change step initial b ∧ ValidTrace step b bs at h
      have hb : initial = b := conserves initial b h.1
      intro last hl
      rcases List.mem_cons.mp hl with hl | hl
      · exact hl.trans hb.symm
      · exact (ih b h.2 last hl).trans hb.symm

end Division

#print axioms translate_comp
#print axioms delta_commute
#print axioms delta_add
#print axioms delta_scale
#print axioms delta_zero_of_zero
#print axioms subtract_generator
#print axioms move_to_remainder
#print axioms trace_preserves

end MathOS.OperatorRefinement
