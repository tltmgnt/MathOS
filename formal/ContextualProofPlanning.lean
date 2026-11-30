import RecursiveGapPlanning

/- Abstract local contexts. This is not a proof of the Python synthesizer. -/
namespace ContextualProofPlanning
open RecursiveGapPlanning

def Discharge {α : Type} (P : α → Prop) : List α → Prop → Prop
  | [], q => q
  | a :: xs, q => P a → Discharge P xs q

theorem discharge_iff {α : Type} (P : α → Prop) (xs : List α) (q : Prop) :
    Discharge P xs q ↔ ((∀ a ∈ xs, P a) → q) := by
  induction xs with
  | nil =>
    constructor
    · intro h _
      exact h
    · intro h
      apply h
      intro a ha
      simp at ha
  | cons a xs ih =>
    constructor
    · intro h all
      exact ih.mp (h (all a (by simp))) (fun b hb => all b (by simp [hb]))
    · intro h ha
      apply ih.mpr
      intro hs
      apply h
      intro b hb
      rcases List.mem_cons.mp hb with hb | hb
      · subst b
        exact ha
      · exact hs b hb

theorem discharge_weaken {α : Type} (P : α → Prop) (xs ys : List α)
    (q : Prop) (sub : ∀ a ∈ xs, a ∈ ys) :
    Discharge P xs q → Discharge P ys q := by
  intro h
  apply (discharge_iff P ys q).mpr
  intro hy
  exact (discharge_iff P xs q).mp h (fun a ha => hy a (sub a ha))

theorem discharge_membership {α : Type} (P : α → Prop) (xs : List α)
    (a : α) (ha : a ∈ xs) : Discharge P xs (P a) :=
  (discharge_iff P xs (P a)).mpr (fun h => h a ha)

theorem discharge_apply {α : Type} (P : α → Prop) (xs : List α)
    (q : Prop) (h : Discharge P xs q) (all : ∀ a ∈ xs, P a) : q :=
  (discharge_iff P xs q).mp h all

def ContextSeed {α : Type} (seed : α → Prop) (xs : List α) (a : α) : Prop :=
  seed a ∨ a ∈ xs

theorem context_grounded_mono {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (xs ys : List α)
    (sub : ∀ a ∈ xs, a ∈ ys) (n : Nat) (a : α) :
    Grounded (ContextSeed seed xs) rule n a →
    Grounded (ContextSeed seed ys) rule n a := by
  induction n generalizing a with
  | zero =>
    intro h
    rcases h with h | h
    · exact Or.inl h
    · exact Or.inr (sub a h)
  | succ n ih =>
    intro h
    rcases h with h | ⟨ps, hr, hp⟩
    · exact Or.inl (ih a h)
    · exact Or.inr ⟨ps, hr, fun p hm => ih p (hp p hm)⟩

theorem contextual_sound {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (meaning : α → Prop)
    (base : ∀ a, seed a → meaning a)
    (closed : ∀ ps a, rule ps a → (∀ p ∈ ps, meaning p) → meaning a)
    (xs : List α) (a : α)
    (h : Closure (ContextSeed seed xs) rule a) :
    Discharge meaning xs (meaning a) := by
  apply (discharge_iff meaning xs (meaning a)).mpr
  intro hs
  apply closure_least (ContextSeed seed xs) rule meaning _ closed a h
  intro b hb
  rcases hb with hb | hb
  · exact base b hb
  · exact hs b hb

end ContextualProofPlanning

#print axioms ContextualProofPlanning.discharge_iff
#print axioms ContextualProofPlanning.discharge_weaken
#print axioms ContextualProofPlanning.discharge_membership
#print axioms ContextualProofPlanning.discharge_apply
#print axioms ContextualProofPlanning.context_grounded_mono
#print axioms ContextualProofPlanning.contextual_sound
