import RecursiveGapPlanning

/- Graph-translation semantics independent of the executable round model.
   Rules are assumed sufficient; these theorems do not certify the
   mathematical contents of a rule or the Python graph encoder. -/
namespace RecursiveGapGraphTranslation

open RecursiveGapPlanning

def RestrictSeed {α : Type} (keep seed : α → Prop) (a : α) : Prop :=
  keep a ∧ seed a

def RestrictRule {α : Type} (keep : α → Prop)
    (rule : List α → α → Prop) (ps : List α) (a : α) : Prop :=
  keep a ∧ rule ps a

theorem grounded_restrict {α : Type} (keep seed : α → Prop)
    (rule : List α → α → Prop)
    (backward : ∀ ps a, keep a → rule ps a → ∀ p ∈ ps, keep p)
    (n : Nat) (a : α) (ha : keep a) :
    Grounded (RestrictSeed keep seed) (RestrictRule keep rule) n a ↔
      Grounded seed rule n a := by
  induction n generalizing a with
  | zero =>
    change (keep a ∧ seed a) ↔ seed a
    exact ⟨fun h => h.2, fun h => ⟨ha, h⟩⟩
  | succ n ih =>
    constructor
    · intro h
      rcases h with h | ⟨ps, hr, hp⟩
      · exact Or.inl ((ih a ha).mp h)
      · exact Or.inr ⟨ps, hr.2, fun p hm =>
          (ih p (backward ps a ha hr.2 p hm)).mp (hp p hm)⟩
    · intro h
      rcases h with h | ⟨ps, hr, hp⟩
      · exact Or.inl ((ih a ha).mpr h)
      · exact Or.inr ⟨ps, ⟨ha, hr⟩, fun p hm =>
          (ih p (backward ps a ha hr p hm)).mpr (hp p hm)⟩

theorem closure_restrict {α : Type} (keep seed : α → Prop)
    (rule : List α → α → Prop)
    (backward : ∀ ps a, keep a → rule ps a → ∀ p ∈ ps, keep p)
    (a : α) (ha : keep a) :
    Closure (RestrictSeed keep seed) (RestrictRule keep rule) a ↔
      Closure seed rule a := by
  constructor
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_restrict keep seed rule backward n a ha).mp hn⟩
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_restrict keep seed rule backward n a ha).mpr hn⟩

def ImageSeed {α β : Type} (f : α → β) (seed : α → Prop)
    (b : β) : Prop := ∃ a, seed a ∧ b = f a

def ImageRule {α β : Type} (f : α → β) (rule : List α → α → Prop)
    (qs : List β) (b : β) : Prop :=
  ∃ ps a, rule ps a ∧ qs = ps.map f ∧ b = f a

theorem grounded_rename {α β : Type} (f : α → β)
    (inj : ∀ a b, f a = f b → a = b)
    (seed : α → Prop) (rule : List α → α → Prop) (n : Nat) (a : α) :
    Grounded (ImageSeed f seed) (ImageRule f rule) n (f a) ↔
      Grounded seed rule n a := by
  induction n generalizing a with
  | zero =>
    change (∃ b, seed b ∧ f a = f b) ↔ seed a
    constructor
    · rintro ⟨b, hb, heq⟩
      have hab := inj a b heq
      rw [hab]
      exact hb
    · intro h
      exact ⟨a, h, rfl⟩
  | succ n ih =>
    constructor
    · intro h
      rcases h with h | ⟨qs, ⟨ps, b, hr, hqs, hab⟩, hp⟩
      · exact Or.inl ((ih a).mp h)
      · have heq := inj a b hab
        subst b
        subst qs
        exact Or.inr ⟨ps, hr, fun p hm =>
          (ih p).mp (hp (f p) (List.mem_map.mpr ⟨p, hm, rfl⟩))⟩
    · intro h
      rcases h with h | ⟨ps, hr, hp⟩
      · exact Or.inl ((ih a).mpr h)
      · refine Or.inr ⟨ps.map f, ⟨ps, a, hr, rfl, rfl⟩, ?_⟩
        intro q hm
        obtain ⟨p, hpm, heq⟩ := List.mem_map.mp hm
        rw [← heq]
        exact (ih p).mpr (hp p hpm)

theorem closure_rename {α β : Type} (f : α → β)
    (inj : ∀ a b, f a = f b → a = b)
    (seed : α → Prop) (rule : List α → α → Prop) (a : α) :
    Closure (ImageSeed f seed) (ImageRule f rule) (f a) ↔ Closure seed rule a := by
  constructor
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_rename f inj seed rule n a).mp hn⟩
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_rename f inj seed rule n a).mpr hn⟩

/- Executable deduplication on finite Nat premise lists, preserving
   membership, not necessarily first-occurrence order. -/
def dedupNat : List Nat → List Nat
  | [] => []
  | a :: xs => if a ∈ xs then dedupNat xs else a :: dedupNat xs

theorem mem_dedupNat (xs : List Nat) (p : Nat) :
    p ∈ dedupNat xs ↔ p ∈ xs := by
  induction xs with
  | nil => simp [dedupNat]
  | cons a xs ih =>
    by_cases ha : a ∈ xs
    · simp only [dedupNat, if_pos ha, ih]
      constructor
      · intro hp
        exact List.mem_cons.mpr (Or.inr hp)
      · intro hp
        rcases List.mem_cons.mp hp with hp | hp
        · subst p
          exact ha
        · exact hp
    · simp [dedupNat, ha, ih]

def DedupRule (rule : List Nat → Nat → Prop) (qs : List Nat) (a : Nat) : Prop :=
  ∃ ps, rule ps a ∧ qs = dedupNat ps

theorem grounded_dedup (seed : Nat → Prop) (rule : List Nat → Nat → Prop)
    (n a : Nat) :
    Grounded seed (DedupRule rule) n a ↔ Grounded seed rule n a := by
  induction n generalizing a with
  | zero => rfl
  | succ n ih =>
    constructor
    · intro h
      rcases h with h | ⟨qs, ⟨ps, hr, hqs⟩, hp⟩
      · exact Or.inl ((ih a).mp h)
      · subst qs
        exact Or.inr ⟨ps, hr, fun p hm =>
          (ih p).mp (hp p ((mem_dedupNat ps p).mpr hm))⟩
    · intro h
      rcases h with h | ⟨ps, hr, hp⟩
      · exact Or.inl ((ih a).mpr h)
      · exact Or.inr ⟨dedupNat ps, ⟨ps, hr, rfl⟩, fun p hm =>
          (ih p).mpr (hp p ((mem_dedupNat ps p).mp hm))⟩

theorem closure_dedup (seed : Nat → Prop) (rule : List Nat → Nat → Prop)
    (a : Nat) : Closure seed (DedupRule rule) a ↔ Closure seed rule a := by
  constructor
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_dedup seed rule n a).mp hn⟩
  · rintro ⟨n, hn⟩
    exact ⟨n, (grounded_dedup seed rule n a).mpr hn⟩

/- A list of rule heads is sufficient for the finite-stage bound.
   Leaves outside it cannot become newly grounded by a rule. -/
theorem rule_head_bound {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (heads : List α)
    (all_heads : ∀ ps a, rule ps a → a ∈ heads) (a : α) :
    Closure seed rule a ↔ Grounded seed rule heads.length a := by
  apply finite_stabilization seed rule heads
  intro b hb n h
  rcases h with h | ⟨ps, hr, _⟩
  · exact h
  · exact False.elim (hb (all_heads ps b hr))

theorem reachable_head_bound {α : Type} (keep seed : α → Prop)
    (rule : List α → α → Prop) (heads : List α)
    (backward : ∀ ps a, keep a → rule ps a → ∀ p ∈ ps, keep p)
    (all_heads : ∀ ps a, keep a → rule ps a → a ∈ heads)
    (a : α) (ha : keep a) :
    Closure seed rule a ↔ Grounded seed rule heads.length a := by
  have hc := closure_restrict keep seed rule backward a ha
  have hg := grounded_restrict keep seed rule backward heads.length a ha
  have hb := rule_head_bound (RestrictSeed keep seed) (RestrictRule keep rule)
    heads (fun ps b hr => all_heads ps b hr.1 hr.2) a
  exact hc.symm.trans (hb.trans hg)

end RecursiveGapGraphTranslation

#print axioms RecursiveGapGraphTranslation.grounded_restrict
#print axioms RecursiveGapGraphTranslation.closure_restrict
#print axioms RecursiveGapGraphTranslation.grounded_rename
#print axioms RecursiveGapGraphTranslation.closure_rename
#print axioms RecursiveGapGraphTranslation.mem_dedupNat
#print axioms RecursiveGapGraphTranslation.grounded_dedup
#print axioms RecursiveGapGraphTranslation.closure_dedup
#print axioms RecursiveGapGraphTranslation.rule_head_bound
#print axioms RecursiveGapGraphTranslation.reachable_head_bound
