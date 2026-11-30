/- Finite-round semantic soundness, not Python refinement.
   Kernel replay pending at initial submission. -/
namespace RecursiveGapPlanning

def Grounded {α : Type} (seed : α → Prop) (rule : List α → α → Prop) :
    Nat → α → Prop
  | 0, a => seed a
  | n + 1, a => Grounded seed rule n a ∨
      ∃ ps, rule ps a ∧ ∀ p ∈ ps, Grounded seed rule n p

theorem sound {α : Type} (seed : α → Prop) (rule : List α → α → Prop)
    (P : α → Prop) (base : ∀ a, seed a → P a)
    (closed : ∀ (ps : List α) (a : α), rule ps a →
      (∀ p ∈ ps, P p) → P a) :
    ∀ n a, Grounded seed rule n a → P a := by
  intro n
  induction n with
  | zero =>
    intro a h
    exact base a h
  | succ n ih =>
    intro a h
    change Grounded seed rule n a ∨
      (∃ ps, rule ps a ∧ ∀ p ∈ ps, Grounded seed rule n p) at h
    rcases h with h | ⟨ps, hr, hp⟩
    · exact ih a h
    · exact closed ps a hr (fun p hm => ih p (hp p hm))

end RecursiveGapPlanning
