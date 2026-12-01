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

/- Composition with an explicit local context; admitted record
   propositions are arguments, not axioms introduced into the context. -/
theorem discharge_append {α : Type} (P : α → Prop) (xs ys : List α) (q : Prop) :
    Discharge P (xs ++ ys) q ↔ Discharge P xs (Discharge P ys q) := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    change (P a → Discharge P (xs ++ ys) q) ↔ (P a → Discharge P xs (Discharge P ys q))
    exact ⟨fun h ha => ih.mp (h ha), fun h ha => ih.mpr (h ha)⟩

theorem discharge_mp {α : Type} (P : α → Prop) (xs : List α) (p q : Prop) :
    Discharge P xs (p → q) → Discharge P xs p → Discharge P xs q := by
  intro hf hp
  apply (discharge_iff P xs q).mpr
  intro all
  exact (discharge_iff P xs (p → q)).mp hf all ((discharge_iff P xs p).mp hp all)

theorem discharge_records {α : Type} (P : α → Prop) (rs xs : List α) (q : Prop)
    (h : Discharge P (rs ++ xs) q) (records : ∀ r ∈ rs, P r) :
    Discharge P xs q :=
  discharge_apply P rs (Discharge P xs q) ((discharge_append P rs xs q).mp h) records

theorem discharge_cut {α : Type} (P : α → Prop) (xs ys : List α) (q : Prop)
    (h : Discharge P ys q) (premises : ∀ y ∈ ys, Discharge P xs (P y)) :
    Discharge P xs q := by
  apply (discharge_iff P xs q).mpr
  intro all
  apply (discharge_iff P ys q).mp h
  intro y hy
  exact (discharge_iff P xs (P y)).mp (premises y hy) all

/- Inventory ordering is a scheduling choice: for a fixed sound rule
   system, extending the available record prefix preserves derivability.
   These statements do not prove the Python checkpoint implementation. -/
theorem retrieval_prefix_mono {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (rs more hs : List α) (n : Nat) (a : α) :
    Grounded (ContextSeed seed (rs ++ hs)) rule n a →
      Grounded (ContextSeed seed ((rs ++ more) ++ hs)) rule n a := by
  apply context_grounded_mono seed rule (rs ++ hs) ((rs ++ more) ++ hs)
  intro b hb
  rcases List.mem_append.mp hb with hb | hb
  · exact List.mem_append.mpr (Or.inl (List.mem_append.mpr (Or.inl hb)))
  · exact List.mem_append.mpr (Or.inr hb)

theorem retrieval_prefix_sound {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (meaning : α → Prop)
    (base : ∀ a, seed a → meaning a)
    (closed : ∀ ps a, rule ps a → (∀ p ∈ ps, meaning p) → meaning a)
    (rs hs : List α) (a : α)
    (records : ∀ r ∈ rs, meaning r)
    (h : Closure (ContextSeed seed (rs ++ hs)) rule a) :
    Discharge meaning hs (meaning a) :=
  discharge_records meaning rs hs (meaning a)
    (contextual_sound seed rule meaning base closed (rs ++ hs) a h) records

/- A one-deletion test certifies inclusion minimality only for a
   monotone feasibility predicate with exact negative information.
   Search failure or a rejected candidate is not such information. -/
theorem deletion_failure_persists {α : Type} (feasible : (α → Prop) → Prop)
    (mono : ∀ S T, Included S T → feasible S → feasible T)
    (S T : α → Prop) (a : α) (sub : Included T S)
    (failed : ¬ feasible (fun x => S x ∧ x ≠ a)) :
    ¬ feasible (fun x => T x ∧ x ≠ a) := by
  intro h
  apply failed
  exact mono _ _ (fun x hx => ⟨sub x hx.1, hx.2⟩) h

theorem single_deletion_minimal {α : Type} (feasible : (α → Prop) → Prop)
    (mono : ∀ S T, Included S T → feasible S → feasible T)
    (S T : α → Prop) (sub : Included T S)
    (strict : ∃ a, S a ∧ ¬ T a)
    (failed : ∀ a, S a → ¬ feasible (fun x => S x ∧ x ≠ a)) :
    ¬ feasible T := by
  obtain ⟨a, ha, hnot⟩ := strict
  intro ht
  apply failed a ha
  apply mono T (fun x => S x ∧ x ≠ a) _ ht
  intro x hx
  refine ⟨sub x hx, ?_⟩
  intro heq
  subst x
  exact hnot hx

/- Quantified schema specialization keeps conditional hypotheses
   explicit. These are abstract logical results, not a verified matcher. -/
theorem specialize_discharge {α β : Type} (P : α → Prop)
    (hs : List α) (Q : β → Prop)
    (h : ∀ x, Discharge P hs (Q x)) (x : β) :
    Discharge P hs (Q x) :=
  h x

theorem specialize_conditional_mp {α β : Type} (P : α → Prop)
    (hs : List α) (H C : β → Prop)
    (schema : ∀ x, H x → C x) (x : β)
    (premise : Discharge P hs (H x)) :
    Discharge P hs (C x) := by
  apply (discharge_iff P hs (C x)).mpr
  intro all
  exact schema x ((discharge_iff P hs (H x)).mp premise all)

theorem specialize_dependent_conditional {α β : Type} (P : α → Prop)
    (hs : List α) (D : β → Type) (H C : ∀ x, D x → Prop)
    (schema : ∀ x y, H x y → C x y) (x : β) (y : D x)
    (premise : Discharge P hs (H x y)) :
    Discharge P hs (C x y) := by
  apply (discharge_iff P hs (C x y)).mpr
  intro all
  exact schema x y ((discharge_iff P hs (H x y)).mp premise all)

/- Partial substitutions as functions into Option. Agreement uses equality
   of semantic values; Python's syntactic alpha comparison is not proved
   equivalent to this abstract model here. -/
def BindingExtends {α β : Type} (p q : α → Option β) : Prop :=
  ∀ a b, p a = some b → q a = some b

def BindingAgree {α β : Type} (p q : α → Option β) : Prop :=
  ∀ a b c, p a = some b → q a = some c → b = c

def mergeBinding {α β : Type} (p q : α → Option β) (a : α) : Option β :=
  match p a with
  | some b => some b
  | none => q a

theorem merge_binding_left {α β : Type} (p q : α → Option β) :
    BindingExtends p (mergeBinding p q) := by
  intro a b h
  simp [mergeBinding, h]

theorem merge_binding_right {α β : Type} (p q : α → Option β)
    (agree : BindingAgree p q) :
    BindingExtends q (mergeBinding p q) := by
  intro a b hb
  cases hp : p a with
  | none => simp [mergeBinding, hp, hb]
  | some c =>
    have hc := agree a c b hp hb
    simp [mergeBinding, hp, hc]

theorem agreement_of_extension {α β : Type} (p q r : α → Option β)
    (hp : BindingExtends p r) (hq : BindingExtends q r) :
    BindingAgree p q := by
  intro a b c hb hc
  exact Option.some.inj ((hp a b hb).symm.trans (hq a c hc))

theorem merge_binding_least {α β : Type} (p q r : α → Option β)
    (hp : BindingExtends p r) (hq : BindingExtends q r) :
    BindingExtends (mergeBinding p q) r := by
  intro a b h
  cases heq : p a with
  | none =>
    apply hq a b
    simpa [mergeBinding, heq] using h
  | some c =>
    have hc : c = b := Option.some.inj (by simpa [mergeBinding, heq] using h)
    subst c
    exact hp a b heq

theorem binding_compatible_iff {α β : Type} (p q : α → Option β) :
    BindingAgree p q ↔ ∃ r, BindingExtends p r ∧ BindingExtends q r := by
  constructor
  · intro h
    exact ⟨mergeBinding p q, merge_binding_left p q, merge_binding_right p q h⟩
  · rintro ⟨r, hp, hq⟩
    exact agreement_of_extension p q r hp hq

/- Lexical masking models the binder boundary for closed substitutions.
   This is an abstract lookup result, not a full UMIR substitution proof. -/
def maskBinding {α β : Type} [DecidableEq α] (p : α → Option β) (b : α) (a : α) :
    Option β :=
  if a = b then none else p a

theorem mask_binding_self {α β : Type} [DecidableEq α] (p : α → Option β) (b : α) :
    maskBinding p b b = none := by
  simp [maskBinding]

theorem mask_binding_other {α β : Type} [DecidableEq α] (p : α → Option β)
    (a b : α) (h : a ≠ b) : maskBinding p b a = p a := by
  simp [maskBinding, h]

theorem mask_binding_commute {α β : Type} [DecidableEq α] (p : α → Option β) (b c a : α) :
    maskBinding (maskBinding p b) c a = maskBinding (maskBinding p c) b a := by
  by_cases hb : a = b
  · simp [maskBinding, hb]
  · by_cases hc : a = c
    · simp [maskBinding, hb, hc]
    · simp [maskBinding, hb, hc]

theorem specialize_nested_dependent {α β : Type} (P : α → Prop)
    (hs : List α) (D : β → Type) (E : ∀ x, D x → Type)
    (H : ∀ x, D x → Prop) (C : ∀ x y, E x y → Prop)
    (schema : ∀ x y, H x y → ∀ z, C x y z) (x : β) (y : D x)
    (premise : Discharge P hs (H x y)) :
    Discharge P hs (∀ z, C x y z) := by
  apply (discharge_iff P hs (∀ z, C x y z)).mpr
  intro all
  exact schema x y ((discharge_iff P hs (H x y)).mp premise all)

/- Inflationary schema growth under a fixed deterministic operator.
   A no-new-instance observation is not evidence of logical completeness. -/
def SchemaGrow {α : Type} (step : (α → Prop) → α → Prop)
    (S : α → Prop) : α → Prop := fun a => S a ∨ step S a

theorem schema_growth_extends {α : Type} (step : (α → Prop) → α → Prop)
    (S : α → Prop) : Included S (SchemaGrow step S) := by
  intro a ha
  exact Or.inl ha

theorem schema_growth_mono {α : Type} (step : (α → Prop) → α → Prop)
    (mono : ∀ S T, Included S T → Included (step S) (step T))
    (S T : α → Prop) (sub : Included S T) :
    Included (SchemaGrow step S) (SchemaGrow step T) := by
  intro a ha
  rcases ha with ha | ha
  · exact Or.inl (sub a ha)
  · exact Or.inr (mono S T sub a ha)

theorem schema_growth_stationary {α : Type} (step : (α → Prop) → α → Prop)
    (S : α → Prop) (stable : Included (step S) S) :
    SchemaGrow step S = S := by
  funext a
  apply propext
  exact ⟨fun h => h.elim id (stable a), Or.inl⟩

/- Selection is a hypothetical availability assignment, not an
   admission of all records. Fixed-model closure is monotone in it. -/
def RecordSeed {α ι : Type} (base : α → Prop) (record : ι → α → Prop)
    (S : ι → Prop) (a : α) : Prop :=
  base a ∨ ∃ r, S r ∧ record r a

theorem record_support_mono {α ι : Type} (base : α → Prop)
    (record : ι → α → Prop) (rule : List α → α → Prop)
    (S T : ι → Prop) (sub : Included S T) (a : α)
    (h : Closure (RecordSeed base record S) rule a) :
    Closure (RecordSeed base record T) rule a := by
  apply closure_least (RecordSeed base record S) rule
    (Closure (RecordSeed base record T) rule) _ _ a h
  · intro b hb
    apply closure_seed
    rcases hb with hb | ⟨r, hr, hrec⟩
    · exact Or.inl hb
    · exact Or.inr ⟨r, sub r hr, hrec⟩
  · intro ps b hr hp
    exact closure_closed _ _ ps b hr hp

theorem record_support_conditional_sound {α ι : Type} (base : α → Prop)
    (record : ι → α → Prop) (rule : List α → α → Prop)
    (meaning : α → Prop) (S : ι → Prop) (hs : List α) (a : α)
    (base_sound : ∀ b, base b → meaning b)
    (record_sound : ∀ r b, S r → record r b → meaning b)
    (closed : ∀ ps b, rule ps b → (∀ p ∈ ps, meaning p) → meaning b)
    (h : Closure (ContextSeed (RecordSeed base record S) hs) rule a) :
    Discharge meaning hs (meaning a) := by
  apply contextual_sound (RecordSeed base record S) rule meaning _ closed hs a h
  intro b hb
  rcases hb with hb | ⟨r, hr, hrec⟩
  · exact base_sound b hb
  · exact record_sound r b hr hrec

/- Accepted additive charges in an abstract shared allowance. -/
inductive ChargeTrace (cap : Nat) : Nat → List Nat → Nat → Prop where
  | nil (used : Nat) (ok : used ≤ cap) : ChargeTrace cap used [] used
  | cons (used charge final : Nat) (rest : List Nat)
      (fits : used + charge ≤ cap)
      (tail : ChargeTrace cap (used + charge) rest final) :
      ChargeTrace cap used (charge :: rest) final

theorem charge_trace_bound (cap used : Nat) (charges : List Nat) (final : Nat)
    (h : ChargeTrace cap used charges final) : final ≤ cap := by
  induction h with
  | nil _ ok => exact ok
  | cons _ _ _ _ _ _ ih => exact ih

theorem charge_trace_exact (cap used : Nat) (charges : List Nat) (final : Nat)
    (h : ChargeTrace cap used charges final) :
    final = charges.foldl Nat.add used := by
  induction h with
  | nil => rfl
  | cons _ _ _ _ _ _ ih => exact ih

/- Case analysis discharges each branch assumption separately. -/
theorem discharge_or_elim {α : Type} (P : α → Prop) (xs : List α)
    (a b : α) (q : Prop)
    (major : Discharge P xs (P a ∨ P b))
    (left : Discharge P (xs ++ [a]) q)
    (right : Discharge P (xs ++ [b]) q) :
    Discharge P xs q := by
  apply (discharge_iff P xs q).mpr
  intro hs
  have hl := (discharge_append P xs [a] q).mp left
  have hr := (discharge_append P xs [b] q).mp right
  exact Or.elim ((discharge_iff P xs (P a ∨ P b)).mp major hs)
    ((discharge_iff P xs (Discharge P [a] q)).mp hl hs)
    ((discharge_iff P xs (Discharge P [b] q)).mp hr hs)

theorem discharge_or_comm_forward {α : Type} (P : α → Prop)
    (xs : List α) (a b : α)
    (major : Discharge P xs (P a ∨ P b)) :
    Discharge P xs (P b ∨ P a) := by
  apply discharge_or_elim P xs a b (P b ∨ P a) major
  · apply (discharge_iff P (xs ++ [a]) (P b ∨ P a)).mpr
    intro hs
    exact Or.inr (hs a (by simp))
  · apply (discharge_iff P (xs ++ [b]) (P b ∨ P a)).mpr
    intro hs
    exact Or.inl (hs b (by simp))

/- A grounded major premise can be used without making its disjuncts
   globally established. The meaning of the major is explicitly checked
   against the disjunction. -/
theorem grounded_major_or_elim {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (meaning : α → Prop)
    (base : ∀ a, seed a → meaning a)
    (closed : ∀ ps a, rule ps a → (∀ p ∈ ps, meaning p) → meaning a)
    (xs : List α) (m a b : α) (q : Prop)
    (major : Closure (ContextSeed seed xs) rule m)
    (interpret : meaning m → meaning a ∨ meaning b)
    (left : Discharge meaning (xs ++ [a]) q)
    (right : Discharge meaning (xs ++ [b]) q) :
    Discharge meaning xs q := by
  apply discharge_or_elim meaning xs a b q _ left right
  apply (discharge_iff meaning xs (meaning a ∨ meaning b)).mpr
  intro hs
  exact interpret (discharge_apply meaning xs (meaning m)
    (contextual_sound seed rule meaning base closed xs m major) hs)

theorem grounded_major_branches {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (meaning : α → Prop)
    (base : ∀ a, seed a → meaning a)
    (closed : ∀ ps a, rule ps a → (∀ p ∈ ps, meaning p) → meaning a)
    (xs : List α) (m a b c : α)
    (major : Closure (ContextSeed seed xs) rule m)
    (interpret : meaning m → meaning a ∨ meaning b)
    (left : Closure (ContextSeed seed (xs ++ [a])) rule c)
    (right : Closure (ContextSeed seed (xs ++ [b])) rule c) :
    Discharge meaning xs (meaning c) :=
  grounded_major_or_elim seed rule meaning base closed xs m a b (meaning c)
    major interpret
    (contextual_sound seed rule meaning base closed (xs ++ [a]) c left)
    (contextual_sound seed rule meaning base closed (xs ++ [b]) c right)

/- All three independent obligation families must be covered under one
   availability assignment before a case join can be considered ready. -/
theorem case_obligation_coverage {α : Type}
    (M L R : (α → Prop) → Prop) (s : α → Prop) :
    Covers (JoinFamily M (JoinFamily L R)) s ↔
      Covers M s ∧ Covers L s ∧ Covers R s := by
  rw [covers_join, covers_join]

/- Finite case-frontier aggregation. Unit family contains only the empty
   predicate. The theorem describes coverage, not executable refinement. -/
def aggregateCaseFamily {α : Type} :
    List ((α → Prop) → Prop) → (α → Prop) → Prop
  | [], p => ∀ a, ¬ p a
  | F :: fs, p => JoinFamily F (aggregateCaseFamily fs) p

theorem aggregate_case_coverage {α : Type}
    (fs : List ((α → Prop) → Prop)) (s : α → Prop) :
    Covers (aggregateCaseFamily fs) s ↔ ∀ F ∈ fs, Covers F s := by
  induction fs with
  | nil =>
    constructor
    · intro _ F h
      simp at h
    · intro _
      exact ⟨fun _ => False, fun _ h => h, fun _ h => False.elim h⟩
  | cons F fs ih =>
    change Covers (JoinFamily F (aggregateCaseFamily fs)) s ↔
      ∀ G ∈ F :: fs, Covers G s
    rw [covers_join, ih]
    constructor
    · rintro ⟨head, tail⟩ G h
      rcases List.mem_cons.mp h with h | h
      · subst G
        exact head
      · exact tail G h
    · intro all
      exact ⟨all F (by simp), fun G h => all G (List.mem_cons.mpr (Or.inr h))⟩

/- A common independent acquisition assignment refines each scoped
   family separately. This is extensional coverage, not a claim that
   the executable discovery process succeeds or is complete. -/
theorem aggregate_case_residual_coverage {α : Type}
    (fs : List ((α → Prop) → Prop)) (R s : α → Prop) :
    Covers (aggregateCaseFamily fs) (fun a => s a ∨ R a) ↔
      ∀ F ∈ fs, Covers (ResidualFamily R F) s := by
  rw [aggregate_case_coverage]
  constructor
  · intro all F h
    exact (covers_residual R F s).mpr (all F h)
  · intro all F h
    exact (covers_residual R F s).mp (all F h)

/- A branch-specific sufficient selection need not use the whole pool.
   The union of such selections stays within the pool and covers every
   branch. This does not establish the minimum size of the union. -/
theorem selected_case_union_coverage {α ι : Type}
    (F : ι → (α → Prop) → Prop) (T : ι → α → Prop) (R : α → Prop)
    (inside : ∀ i, Included (T i) R)
    (sufficient : ∀ i, Covers (F i) (T i)) :
    Included (fun a => ∃ i, T i a) R ∧
      ∀ i, Covers (F i) (fun a => ∃ j, T j a) := by
  constructor
  · intro a ha
    rcases ha with ⟨i, hi⟩
    exact inside i a hi
  · intro i
    rcases sufficient i with ⟨p, hp, hs⟩
    exact ⟨p, hp, fun a ha => ⟨i, hs a ha⟩⟩

/- A fixed modeled case frontier remains covered after withdrawal
   precisely when each family has a supported witness avoiding withdrawal.
   This is not an executable replay or proof-repair completeness theorem. -/
theorem aggregate_case_withdrawal_coverage {α : Type}
    (fs : List ((α → Prop) → Prop)) (S W : α → Prop) :
    Covers (aggregateCaseFamily fs) (fun a => S a ∧ ¬ W a) ↔
      ∀ F ∈ fs, ∃ p, F p ∧ Included p S ∧ (∀ a, p a → ¬ W a) := by
  rw [aggregate_case_coverage]
  constructor
  · intro all F hF
    rcases all F hF with ⟨p, hp, hs⟩
    exact ⟨p, hp, fun a ha => (hs a ha).1, fun a ha => (hs a ha).2⟩
  · intro all F hF
    rcases all F hF with ⟨p, hp, hs, hw⟩
    exact ⟨p, hp, fun a ha => ⟨hs a ha, hw a ha⟩⟩

/- Two disjoint sufficient supports cannot both be blocked by
   withdrawing a single obligation. This is a statement about a fixed
   modeled family, not about independence of concrete proof recipes. -/
theorem disjoint_support_single_withdrawal {α : Type}
    (F : (α → Prop) → Prop) (p q S : α → Prop) (w : α)
    (hp : F p) (hq : F q)
    (ps : Included p S) (qs : Included q S)
    (disjoint : ∀ a, p a → ¬ q a) :
    Covers F (fun a => S a ∧ a ≠ w) := by
  classical
  by_cases hw : p w
  · refine ⟨q, hq, ?_⟩
    intro a ha
    refine ⟨qs a ha, ?_⟩
    intro eq
    subst a
    exact disjoint w hw ha
  · refine ⟨p, hp, ?_⟩
    intro a ha
    refine ⟨ps a ha, ?_⟩
    intro eq
    subst a
    exact hw ha

/- A portfolio is disabled exactly when withdrawal intersects every
   available support. Classical extensional duality, not a claim that
   any concrete proof enumeration is complete. -/
theorem portfolio_withdrawal_duality {α : Type}
    (F : (α → Prop) → Prop) (S W : α → Prop) :
    (¬ Covers F (fun a => S a ∧ ¬ W a)) ↔
      ∀ p, F p → Included p S → ∃ a, p a ∧ W a := by
  classical
  constructor
  · intro blocked p hp hs
    apply Classical.byContradiction
    intro h
    apply blocked
    refine ⟨p, hp, ?_⟩
    intro a ha
    exact ⟨hs a ha, fun hw => h ⟨a, ha, hw⟩⟩
  · intro hit covered
    rcases covered with ⟨p, hp, hs⟩
    obtain ⟨a, ha, hw⟩ := hit p hp (fun b hb => (hs b hb).1)
    exact (hs a ha).2 hw

/- Adding a support cannot disable previously covered availability,
   including availability after an arbitrary withdrawal. -/
theorem portfolio_expansion_preserves_coverage {α : Type}
    (F G : (α → Prop) → Prop) (S W : α → Prop)
    (extension : ∀ p, F p → G p)
    (covered : Covers F (fun a => S a ∧ ¬ W a)) :
    Covers G (fun a => S a ∧ ¬ W a) := by
  rcases covered with ⟨p, hp, hs⟩
  exact ⟨p, extension p hp, hs⟩

theorem selected_case_union_quarantine {α β : Type}
    (D : α → β → Prop) (Q : β → Prop) (ps : List α) :
    (∃ d, Q d ∧ (∃ p ∈ ps, D p d)) ↔
      ∃ p ∈ ps, ∃ d, D p d ∧ Q d := by
  constructor
  · rintro ⟨d, hq, p, hp, hd⟩
    exact ⟨p, hp, d, hd, hq⟩
  · rintro ⟨p, hp, d, hd, hq⟩
    exact ⟨d, hq, p, hp, hd⟩

end ContextualProofPlanning

#print axioms ContextualProofPlanning.discharge_iff
#print axioms ContextualProofPlanning.discharge_weaken
#print axioms ContextualProofPlanning.discharge_membership
#print axioms ContextualProofPlanning.discharge_apply
#print axioms ContextualProofPlanning.context_grounded_mono
#print axioms ContextualProofPlanning.contextual_sound

#print axioms ContextualProofPlanning.discharge_append
#print axioms ContextualProofPlanning.discharge_mp
#print axioms ContextualProofPlanning.discharge_records
#print axioms ContextualProofPlanning.discharge_cut

#print axioms ContextualProofPlanning.retrieval_prefix_mono
#print axioms ContextualProofPlanning.retrieval_prefix_sound

#print axioms ContextualProofPlanning.deletion_failure_persists
#print axioms ContextualProofPlanning.single_deletion_minimal

#print axioms ContextualProofPlanning.specialize_discharge
#print axioms ContextualProofPlanning.specialize_conditional_mp
#print axioms ContextualProofPlanning.specialize_dependent_conditional

#print axioms ContextualProofPlanning.merge_binding_left
#print axioms ContextualProofPlanning.merge_binding_right
#print axioms ContextualProofPlanning.agreement_of_extension
#print axioms ContextualProofPlanning.merge_binding_least
#print axioms ContextualProofPlanning.binding_compatible_iff

#print axioms ContextualProofPlanning.mask_binding_self
#print axioms ContextualProofPlanning.mask_binding_other
#print axioms ContextualProofPlanning.mask_binding_commute
#print axioms ContextualProofPlanning.specialize_nested_dependent

#print axioms ContextualProofPlanning.schema_growth_extends
#print axioms ContextualProofPlanning.schema_growth_mono
#print axioms ContextualProofPlanning.schema_growth_stationary

#print axioms ContextualProofPlanning.record_support_mono
#print axioms ContextualProofPlanning.record_support_conditional_sound

#print axioms ContextualProofPlanning.charge_trace_bound
#print axioms ContextualProofPlanning.charge_trace_exact

#print axioms ContextualProofPlanning.discharge_or_elim
#print axioms ContextualProofPlanning.discharge_or_comm_forward

#print axioms ContextualProofPlanning.grounded_major_or_elim
#print axioms ContextualProofPlanning.grounded_major_branches

#print axioms ContextualProofPlanning.case_obligation_coverage

#print axioms ContextualProofPlanning.aggregate_case_coverage

#print axioms ContextualProofPlanning.aggregate_case_residual_coverage

#print axioms ContextualProofPlanning.selected_case_union_coverage

#print axioms ContextualProofPlanning.aggregate_case_withdrawal_coverage

#print axioms ContextualProofPlanning.disjoint_support_single_withdrawal

#print axioms ContextualProofPlanning.portfolio_withdrawal_duality

#print axioms ContextualProofPlanning.portfolio_expansion_preserves_coverage

#print axioms ContextualProofPlanning.selected_case_union_quarantine
