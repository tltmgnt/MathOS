/- Candidate bridge to the exact #531 RecursiveGapPlanning.lean file.
   Replay by concatenating after that source (see assurance kernel test).
   This is still an abstract predicate model, not Python refinement. -/
namespace MathOS.Assurance.Recursive
open RecursiveGapPlanning

def Replacement {α : Type} (leaf seed : α → Prop) [DecidablePred leaf]
    (rule : List α → α → Prop) : Nat → α → Prop
  | 0, a => seed a
  | n + 1, a => if leaf a then seed a else
      ∃ ps, rule ps a ∧ ∀ p ∈ ps, Replacement leaf seed rule n p

theorem replacement_grounded {α : Type} (leaf seed : α → Prop)
    [DecidablePred leaf] (rule : List α → α → Prop)
    (seed_leaf : ∀ a, seed a → leaf a)
    (no_leaf_head : ∀ ps a, rule ps a → ¬ leaf a) :
    ∀ n a, Replacement leaf seed rule n a ↔ Grounded seed rule n a := by
  intro n
  induction n with
  | zero =>
    intro a
    rfl
  | succ n ih =>
    intro a
    rw [grounded_unroll]
    change (if leaf a then seed a else
      (∃ ps, rule ps a ∧ ∀ p ∈ ps, Replacement leaf seed rule n p)) ↔
      (seed a ∨ ∃ ps, rule ps a ∧ ∀ p ∈ ps, Grounded seed rule n p)
    by_cases h : leaf a
    · rw [if_pos h]
      constructor
      · exact Or.inl
      · rintro (hs | ⟨ps, hr, _⟩)
        · exact hs
        · exact False.elim (no_leaf_head ps a hr h)
    · rw [if_neg h]
      constructor
      · rintro ⟨ps, hr, hp⟩
        exact Or.inr ⟨ps, hr, fun p hm => (ih p).mp (hp p hm)⟩
      · rintro (hs | ⟨ps, hr, hp⟩)
        · exact False.elim (h (seed_leaf a hs))
        · exact ⟨ps, hr, fun p hm => (ih p).mpr (hp p hm)⟩

theorem replacement_complete {α : Type} (leaf seed : α → Prop)
    [DecidablePred leaf] (rule : List α → α → Prop)
    (seed_leaf : ∀ a, seed a → leaf a)
    (no_leaf_head : ∀ ps a, rule ps a → ¬ leaf a)
    (xs : List α) (outside_leaf : ∀ a, a ∉ xs → leaf a)
    (a : α) :
    Replacement leaf seed rule xs.length a ↔ Closure seed rule a := by
  have outside : ∀ v, v ∉ xs → ∀ n,
      Grounded seed rule (n + 1) v → Grounded seed rule n v := by
    intro v hv n h
    rcases (grounded_unroll seed rule n v).mp h with hs | ⟨ps, hr, _⟩
    · have hseed : Grounded seed rule 0 v := hs
      simpa using grounded_add seed rule 0 n v hseed
    · exact False.elim (no_leaf_head ps v hr (outside_leaf v hv))
  exact (replacement_grounded leaf seed rule seed_leaf no_leaf_head xs.length a).trans
    (finite_stabilization seed rule xs outside a).symm

end MathOS.Assurance.Recursive

#print axioms MathOS.Assurance.Recursive.replacement_grounded
#print axioms MathOS.Assurance.Recursive.replacement_complete
