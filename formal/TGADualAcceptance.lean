/-!
# Dual-family acceptance for monotone proof-gap models

Abstract predicate semantics. The theorem does not verify Python execution,
DPLL search, graph translation, or the mathematical sufficiency of authored rules.
-/
namespace TGADual

universe u
abbrev Selection (α : Type u) := α → Prop

def Included {α : Type u} (s t : Selection α) : Prop :=
  ∀ x, s x → t x

def Complement {α : Type u} (s : Selection α) : Selection α :=
  fun x => ¬ s x

def Delete {α : Type u} (s : Selection α) (x : α) : Selection α :=
  fun y => s y ∧ y ≠ x

def Monotone {α : Type u} (f : Selection α → Prop) : Prop :=
  ∀ s t, Included s t → f s → f t

-- A Horn-style rule is accepted as supplied, not proven as mathematics.
def Closed {α : Type u} (rules : α → Selection α → Prop)
    (s : Selection α) : Prop :=
  ∀ head premises, rules head premises → Included premises s → s head

def Grounded {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled : Selection α) : Selection α :=
  fun x => ∀ known : Selection α,
    Included external known → Included enabled known → Closed rules known → known x

theorem grounded_contains_enabled {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled : Selection α) :
    Included enabled (Grounded external rules enabled) := by
  intro x hx known _ he _
  exact he x hx

theorem grounded_contains_external {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled : Selection α) :
    Included external (Grounded external rules enabled) := by
  intro x hx known he _ _
  exact he x hx

theorem grounded_closed {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled : Selection α) :
    Closed rules (Grounded external rules enabled) := by
  intro head premises hr hp known he hs hc
  apply hc head premises hr
  intro x hx
  exact hp x hx known he hs hc

theorem grounded_least {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled known : Selection α)
    (he : Included external known) (hs : Included enabled known)
    (hc : Closed rules known) :
    Included (Grounded external rules enabled) known := by
  intro x hx
  exact hx known he hs hc

theorem grounded_target_monotone {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (target : α) :
    Monotone (fun enabled => Grounded external rules enabled target) := by
  intro s t hst hs known he ht hc
  apply hs known he
  · intro x hx
    exact ht x (hst x hx)
  · exact hc

def MinimalCompletion {α : Type u} (f : Selection α → Prop)
    (s : Selection α) : Prop :=
  f s ∧ ∀ t, f t → Included t s → Included s t

def MinimalBlocker {α : Type u} (f : Selection α → Prop)
    (b : Selection α) : Prop :=
  ¬ f (Complement b) ∧
    ∀ t, (¬ f (Complement t)) → Included t b → Included b t

def CompletionLocal {α : Type u} (f : Selection α → Prop)
    (s : Selection α) : Prop :=
  f s ∧ ∀ x, s x → ¬ f (Delete s x)

def BlockerLocal {α : Type u} (f : Selection α → Prop)
    (b : Selection α) : Prop :=
  ¬ f (Complement b) ∧ ∀ x, b x → f (Complement (Delete b x))

theorem completion_local_minimal {α : Type u} (f : Selection α → Prop)
    (mono : Monotone f) (s : Selection α) (h : CompletionLocal f s) :
    MinimalCompletion f s := by
  constructor
  · exact h.left
  · intro t ht hts x hx
    apply Classical.byContradiction
    intro hxt
    have hi : Included t (Delete s x) := by
      intro y hy
      refine ⟨hts y hy, ?_⟩
      intro eq
      exact hxt (eq ▸ hy)
    exact h.right x hx (mono t (Delete s x) hi ht)

theorem blocker_local_minimal {α : Type u} (f : Selection α → Prop)
    (mono : Monotone f) (b : Selection α) (h : BlockerLocal f b) :
    MinimalBlocker f b := by
  constructor
  · exact h.left
  · intro t ht htb x hx
    apply Classical.byContradiction
    intro hxt
    have hi : Included (Complement (Delete b x)) (Complement t) := by
      intro y hy hty
      apply hy
      refine ⟨htb y hty, ?_⟩
      intro eq
      exact hxt (eq ▸ hty)
    exact ht (mono (Complement (Delete b x)) (Complement t) hi (h.right x hx))

def Covered {α : Type u} (C B : Selection α → Prop) (s : Selection α) : Prop :=
  (∃ c, C c ∧ Included c s) ∨ (∃ b, B b ∧ Included b (Complement s))

-- The uncovered-assignment CNF expresses the conjunction below.
-- This is the abstract proposition, not a verified CNF encoding.
def Uncovered {α : Type u} (C B : Selection α → Prop) (s : Selection α) : Prop :=
  (∀ c, C c → ¬ Included c s) ∧ (∀ b, B b → ¬ Included b (Complement s))

theorem coverage_iff_no_uncovered {α : Type u} (C B : Selection α → Prop) :
    (∀ s, Covered C B s) ↔ (¬ ∃ s, Uncovered C B s) := by
  constructor
  · intro h ⟨s, hu⟩
    cases h s with
    | inl hc =>
      obtain ⟨c, hm, hi⟩ := hc
      exact hu.left c hm hi
    | inr hb =>
      obtain ⟨b, hm, hi⟩ := hb
      exact hu.right b hm hi
  · intro h s
    apply Classical.byContradiction
    intro hn
    apply h
    refine ⟨s, ?_⟩
    constructor
    · intro c hc hi
      exact hn (Or.inl ⟨c, hc, hi⟩)
    · intro b hb hi
      exact hn (Or.inr ⟨b, hb, hi⟩)

theorem disjoint_flip {α : Type u} (b s : Selection α)
    (h : Included b (Complement s)) : Included s (Complement b) := by
  intro x hs hb
  exact h x hb hs

theorem completion_characterization {α : Type u}
    (f C B : Selection α → Prop) (mono : Monotone f)
    (hc : ∀ c, C c → CompletionLocal f c)
    (hb : ∀ b, B b → BlockerLocal f b)
    (cover : ∀ s, Covered C B s) (s : Selection α) :
    f s ↔ ∃ c, C c ∧ Included c s := by
  constructor
  · intro hs
    cases cover s with
    | inl h => exact h
    | inr h =>
      obtain ⟨b, hmem, hi⟩ := h
      exact False.elim ((hb b hmem).left (mono s (Complement b) (disjoint_flip b s hi) hs))
  · intro ⟨c, hmem, hi⟩
    exact mono c s hi (hc c hmem).left

theorem blocker_characterization {α : Type u}
    (f C B : Selection α → Prop) (mono : Monotone f)
    (hc : ∀ c, C c → CompletionLocal f c)
    (hb : ∀ b, B b → BlockerLocal f b)
    (cover : ∀ s, Covered C B s) (s : Selection α) :
    (¬ f s) ↔ ∃ b, B b ∧ Included b (Complement s) := by
  constructor
  · intro hs
    cases cover s with
    | inl h =>
      obtain ⟨c, hmem, hi⟩ := h
      exact False.elim (hs (mono c s hi (hc c hmem).left))
    | inr h => exact h
  · intro ⟨b, hmem, hi⟩ hs
    exact (hb b hmem).left (mono s (Complement b) (disjoint_flip b s hi) hs)

-- Exactness up to extensional equality, rather than syntactic list equality.
theorem dual_acceptance {α : Type u}
    (f C B : Selection α → Prop) (mono : Monotone f)
    (hc : ∀ c, C c → CompletionLocal f c)
    (hb : ∀ b, B b → BlockerLocal f b)
    (noGap : ¬ ∃ s, Uncovered C B s) :
    (∀ c, C c → MinimalCompletion f c) ∧
    (∀ b, B b → MinimalBlocker f b) ∧
    (∀ s, MinimalCompletion f s →
      ∃ c, C c ∧ Included c s ∧ Included s c) ∧
    (∀ t, MinimalBlocker f t →
      ∃ b, B b ∧ Included b t ∧ Included t b) := by
  have cover := (coverage_iff_no_uncovered C B).mpr noGap
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro c h
    exact completion_local_minimal f mono c (hc c h)
  · intro b h
    exact blocker_local_minimal f mono b (hb b h)
  · intro s hs
    obtain ⟨c, hm, hi⟩ :=
      (completion_characterization f C B mono hc hb cover s).mp hs.left
    exact ⟨c, hm, hi, hs.right c (hc c hm).left hi⟩
  · intro t ht
    obtain ⟨b, hm, hi⟩ :=
      (blocker_characterization f C B mono hc hb cover (Complement t)).mp ht.left
    have hbt : Included b t := by
      intro x hx
      apply Classical.byContradiction
      exact hi x hx
    exact ⟨b, hm, hbt, ht.right b (hb b hm).left hbt⟩

-- A finite sequence of legal additions, starting from exactly the two seeds.
inductive Trace {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled : Selection α) :
    Selection α → Prop where
  | initial : Trace external rules enabled (fun x => external x ∨ enabled x)
  | fire {known : Selection α} {head : α} {premises : Selection α} :
      Trace external rules enabled known → rules head premises →
      Included premises known →
      Trace external rules enabled (fun x => known x ∨ x = head)

theorem trace_sound {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled known : Selection α)
    (h : Trace external rules enabled known) :
    Included known (Grounded external rules enabled) := by
  induction h with
  | initial =>
    intro x hx
    cases hx with
    | inl he => exact grounded_contains_external external rules enabled x he
    | inr hs => exact grounded_contains_enabled external rules enabled x hs
  | @fire prior head premises _ hr hp ih =>
    intro x hx
    cases hx with
    | inl hk => exact ih x hk
    | inr he =>
      subst x
      apply grounded_closed external rules enabled head premises hr
      intro y hy
      exact ih y (hp y hy)

theorem trace_contains_seeds {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled known : Selection α)
    (h : Trace external rules enabled known) :
    Included external known ∧ Included enabled known := by
  induction h with
  | initial =>
    exact ⟨fun _ hx => Or.inl hx, fun _ hx => Or.inr hx⟩
  | fire _ _ _ ih =>
    exact ⟨fun x hx => Or.inl (ih.left x hx), fun x hx => Or.inl (ih.right x hx)⟩

theorem saturated_trace_exact {α : Type u} (external : Selection α)
    (rules : α → Selection α → Prop) (enabled known : Selection α)
    (h : Trace external rules enabled known) (hc : Closed rules known) :
    ∀ x, known x ↔ Grounded external rules enabled x := by
  have seeds := trace_contains_seeds external rules enabled known h
  intro x
  exact ⟨trace_sound external rules enabled known h x,
    grounded_least external rules enabled known seeds.left seeds.right hc x⟩

end TGADual

#print axioms TGADual.grounded_contains_enabled
#print axioms TGADual.grounded_contains_external
#print axioms TGADual.grounded_closed
#print axioms TGADual.grounded_least
#print axioms TGADual.grounded_target_monotone
#print axioms TGADual.completion_local_minimal
#print axioms TGADual.blocker_local_minimal
#print axioms TGADual.coverage_iff_no_uncovered
#print axioms TGADual.completion_characterization
#print axioms TGADual.blocker_characterization
#print axioms TGADual.dual_acceptance

#print axioms TGADual.trace_sound
#print axioms TGADual.trace_contains_seeds
#print axioms TGADual.saturated_trace_exact
