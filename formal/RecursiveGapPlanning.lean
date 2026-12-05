import Lean

/- Abstract grounded closure and completion algebra, not Python refinement. -/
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

/- Any finite list of premises with finite derivations has a common round.
   No finiteness assumption on the ambient type is needed. -/
theorem grounded_add {α : Type} (seed : α → Prop) (rule : List α → α → Prop)
    (n k : Nat) (a : α) :
    Grounded seed rule n a → Grounded seed rule (n + k) a := by
  induction k with
  | zero =>
    intro h
    simpa using h
  | succ k ih =>
    intro h
    exact Or.inl (ih h)

theorem common_round {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (ps : List α)
    (h : ∀ p ∈ ps, ∃ n, Grounded seed rule n p) :
    ∃ n, ∀ p ∈ ps, Grounded seed rule n p := by
  induction ps with
  | nil =>
    exact ⟨0, by simp⟩
  | cons p ps ih =>
    obtain ⟨n, hn⟩ := h p (by simp)
    obtain ⟨m, hm⟩ := ih (fun q hq => h q (by simp [hq]))
    refine ⟨n + m, ?_⟩
    intro q hq
    rcases List.mem_cons.mp hq with hq | hq
    · subst q
      exact grounded_add seed rule n m p hn
    · have hh := grounded_add seed rule m n q (hm q hq)
      simpa [Nat.add_comm] using hh

def Closure {α : Type} (seed : α → Prop) (rule : List α → α → Prop)
    (a : α) : Prop := ∃ n, Grounded seed rule n a

theorem closure_seed {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (a : α) :
    seed a → Closure seed rule a := fun h => ⟨0, h⟩

theorem closure_closed {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (ps : List α) (a : α)
    (hr : rule ps a) (hp : ∀ p ∈ ps, Closure seed rule p) :
    Closure seed rule a := by
  obtain ⟨n, hn⟩ := common_round seed rule ps hp
  exact ⟨n + 1, Or.inr ⟨ps, hr, hn⟩⟩

theorem closure_least {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (P : α → Prop)
    (base : ∀ a, seed a → P a)
    (closed : ∀ ps a, rule ps a → (∀ p ∈ ps, P p) → P a) :
    ∀ a, Closure seed rule a → P a := by
  intro a h
  obtain ⟨n, hn⟩ := h
  exact sound seed rule P base closed n a hn

/- Conditional completeness of a stable round; not a bound on when
   the Python antichain implementation reaches one. -/
theorem stable_round_complete {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (n : Nat)
    (stable : ∀ a, Grounded seed rule (n + 1) a → Grounded seed rule n a) :
    ∀ a, Closure seed rule a ↔ Grounded seed rule n a := by
  have base : ∀ a, seed a → Grounded seed rule n a := by
    intro a h
    have hz : Grounded seed rule 0 a := h
    simpa using grounded_add seed rule 0 n a hz
  have closed : ∀ ps a, rule ps a →
      (∀ p ∈ ps, Grounded seed rule n p) → Grounded seed rule n a := by
    intro ps a hr hp
    exact stable a (Or.inr ⟨ps, hr, hp⟩)
  intro a
  exact ⟨closure_least seed rule (Grounded seed rule n) base closed a,
    fun h => ⟨n, h⟩⟩

/- Families of predicate-valued sets represent upward-closed completion
   conditions. These are extensional semantic specifications. -/
def Included {α : Type} (p q : α → Prop) : Prop :=
  ∀ a, p a → q a

def Covers {α : Type} (F : (α → Prop) → Prop) (s : α → Prop) : Prop :=
  ∃ p, F p ∧ Included p s

theorem covers_pruning {α : Type} (F K : (α → Prop) → Prop)
    (subfamily : ∀ p, K p → F p)
    (dominates : ∀ p, F p → ∃ q, K q ∧ Included q p)
    (s : α → Prop) : Covers F s ↔ Covers K s := by
  constructor
  · rintro ⟨p, hp, hps⟩
    obtain ⟨q, hq, hqp⟩ := dominates p hp
    exact ⟨q, hq, fun a ha => hps a (hqp a ha)⟩
  · rintro ⟨q, hq, hqs⟩
    exact ⟨q, subfamily q hq, hqs⟩

def JoinFamily {α : Type} (F G : (α → Prop) → Prop) :
    (α → Prop) → Prop :=
  fun r => ∃ p q, F p ∧ G q ∧ r = (fun a => p a ∨ q a)

theorem covers_join {α : Type} (F G : (α → Prop) → Prop)
    (s : α → Prop) : Covers (JoinFamily F G) s ↔ Covers F s ∧ Covers G s := by
  constructor
  · rintro ⟨r, ⟨p, q, hp, hq, rfl⟩, hrs⟩
    exact ⟨⟨p, hp, fun a ha => hrs a (Or.inl ha)⟩,
      ⟨q, hq, fun a ha => hrs a (Or.inr ha)⟩⟩
  · rintro ⟨⟨p, hp, hps⟩, ⟨q, hq, hqs⟩⟩
    refine ⟨(fun a => p a ∨ q a), ⟨p, q, hp, hq, rfl⟩, ?_⟩
    intro a ha
    exact ha.elim (hps a) (hqs a)

def Residual {α : Type} (R p : α → Prop) : α → Prop :=
  fun a => p a ∧ ¬ R a

def ResidualFamily {α : Type} (R : α → Prop) (F : (α → Prop) → Prop) :
    (α → Prop) → Prop :=
  fun q => ∃ p, F p ∧ q = Residual R p

theorem covers_residual {α : Type} (R : α → Prop)
    (F : (α → Prop) → Prop) (s : α → Prop) :
    Covers (ResidualFamily R F) s ↔ Covers F (fun a => s a ∨ R a) := by
  classical
  constructor
  · rintro ⟨q, ⟨p, hp, rfl⟩, hqs⟩
    refine ⟨p, hp, ?_⟩
    intro a ha
    by_cases hr : R a
    · exact Or.inr hr
    · exact Or.inl (hqs a ⟨ha, hr⟩)
  · rintro ⟨p, hp, hps⟩
    refine ⟨Residual R p, ⟨p, hp, rfl⟩, ?_⟩
    intro a ha
    rcases hps a ha.1 with hs | hr
    · exact hs
    · exact False.elim (ha.2 hr)

/- Arithmetic scheduling lemma: the finite-set cardinality bridge to
   this abstract cost function is a separate refinement obligation. -/
def residualCost {ι : Type} (cost : ι → Nat) (contains : ι → Bool)
    (i : ι) : Nat := if contains i then cost i - 1 else cost i

theorem residual_cost_lower {ι : Type} (cost : ι → Nat)
    (contains : ι → Bool) (m : Nat) (lower : ∀ i, m ≤ cost i) :
    ∀ i, m - 1 ≤ residualCost cost contains i := by
  intro i
  have h := lower i
  unfold residualCost
  split <;> omega

theorem shortest_drop {ι : Type} (cost : ι → Nat)
    (contains : ι → Bool) (m : Nat) (positive : 0 < m)
    (lower : ∀ i, m ≤ cost i) :
    (∃ i, residualCost cost contains i = m - 1) ↔
      ∃ i, cost i = m ∧ contains i = true := by
  constructor
  · rintro ⟨i, hi⟩
    have hl := lower i
    cases h : contains i with
    | false =>
      simp [residualCost, h] at hi
      omega
    | true =>
      simp [residualCost, h] at hi
      exact ⟨i, by omega, h⟩
  · rintro ⟨i, hi, h⟩
    exact ⟨i, by simp [residualCost, hi, h]⟩

/- A finite list covering every potentially changing vertex gives a
   uniform stage bound. The list may contain duplicates. -/
noncomputable def tally {α : Type} (P : α → Prop) : List α → Nat
  | [] => 0
  | a :: xs => @ite Nat (P a) (Classical.propDecidable _) 1 0 + tally P xs

theorem tally_bound {α : Type} (P : α → Prop) (xs : List α) :
    tally P xs ≤ xs.length := by
  classical
  induction xs with
  | nil => simp [tally]
  | cons a xs ih =>
    by_cases hp : P a <;> simp [tally, hp] <;> omega

theorem tally_mono {α : Type} (P Q : α → Prop) (xs : List α)
    (h : ∀ a, P a → Q a) : tally P xs ≤ tally Q xs := by
  classical
  induction xs with
  | nil => simp [tally]
  | cons a xs ih =>
    by_cases hp : P a
    · have hq := h a hp
      simp [tally, hp, hq] <;> omega
    · by_cases hq : Q a <;> simp [tally, hp, hq] <;> omega

theorem tally_strict {α : Type} (P Q : α → Prop) (xs : List α)
    (h : ∀ a, P a → Q a) (w : ∃ a, a ∈ xs ∧ Q a ∧ ¬ P a) :
    tally P xs < tally Q xs := by
  classical
  induction xs with
  | nil =>
    obtain ⟨a, ha, _, _⟩ := w
    simp at ha
  | cons a xs ih =>
    obtain ⟨b, hb, hqb, hpb⟩ := w
    rcases List.mem_cons.mp hb with hb | hb
    · subst b
      have htail := tally_mono P Q xs h
      simp [tally, hpb, hqb] <;> omega
    · have htail := ih ⟨b, hb, hqb, hpb⟩
      by_cases hp : P a
      · have hq := h a hp
        simp [tally, hp, hq] <;> omega
      · by_cases hq : Q a <;> simp [tally, hp, hq] <;> omega

theorem finite_stabilization {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (xs : List α)
    (outside : ∀ a, a ∉ xs → ∀ n,
      Grounded seed rule (n + 1) a → Grounded seed rule n a) :
    ∀ a, Closure seed rule a ↔ Grounded seed rule xs.length a := by
  classical
  have stable_exists : ∃ n, n ≤ xs.length ∧
      ∀ a, Grounded seed rule (n + 1) a → Grounded seed rule n a := by
    apply Classical.byContradiction
    intro hn
    have grow : ∀ n, n ≤ xs.length →
        tally (Grounded seed rule n) xs < tally (Grounded seed rule (n + 1)) xs := by
      intro n hle
      have hn' : ¬ (∀ a, Grounded seed rule (n + 1) a → Grounded seed rule n a) :=
        fun hs => hn ⟨n, hle, hs⟩
      have witness : ∃ a, Grounded seed rule (n + 1) a ∧
          ¬ Grounded seed rule n a := by
        apply Classical.byContradiction
        intro hw
        apply hn'
        intro a ha
        apply Classical.byContradiction
        intro hna
        exact hw ⟨a, ha, hna⟩
      obtain ⟨a, hnext, hnot⟩ := witness
      have hm : a ∈ xs := by
        apply Classical.byContradiction
        intro hmem
        exact hnot (outside a hmem n hnext)
      exact tally_strict _ _ xs (fun _ h => Or.inl h) ⟨a, hm, hnext, hnot⟩
    have lower : ∀ n, n ≤ xs.length + 1 → n ≤ tally (Grounded seed rule n) xs := by
      intro n
      induction n with
      | zero => intro _; exact Nat.zero_le _
      | succ n ih =>
        intro hle
        have h1 := ih (by omega)
        have h2 := grow n (by omega)
        omega
    have h := lower (xs.length + 1) (Nat.le_refl _)
    have hcap := tally_bound (Grounded seed rule (xs.length + 1)) xs
    omega
  obtain ⟨n, hn, stable⟩ := stable_exists
  intro a
  constructor
  · intro h
    have h0 := (stable_round_complete seed rule n stable a).mp h
    have h1 := grounded_add seed rule n (xs.length - n) a h0
    have heq : n + (xs.length - n) = xs.length := by omega
    rw [heq] at h1
    exact h1
  · intro h
    exact ⟨xs.length, h⟩

/- Cumulative Boolean derivability agrees with the replacement-round
   recurrence (seed OR a rule whose premises held at the last stage). -/
theorem grounded_unroll {α : Type} (seed : α → Prop)
    (rule : List α → α → Prop) (n : Nat) (a : α) :
    Grounded seed rule (n + 1) a ↔
      seed a ∨ ∃ ps, rule ps a ∧ ∀ p ∈ ps, Grounded seed rule n p := by
  induction n with
  | zero => rfl
  | succ n ih =>
    constructor
    · intro h
      change Grounded seed rule (n + 1) a ∨
        (∃ ps, rule ps a ∧ ∀ p ∈ ps, Grounded seed rule (n + 1) p) at h
      rcases h with h | h
      · rcases ih.mp h with hs | ⟨ps, hr, hp⟩
        · exact Or.inl hs
        · exact Or.inr ⟨ps, hr, fun p hm => Or.inl (hp p hm)⟩
      · exact Or.inr h
    · intro h
      rcases h with hs | hr
      · exact Or.inl (ih.mpr (Or.inl hs))
      · exact Or.inr hr

/- Abstract family fold: empty conjunction is the empty requirement;
   pairwise unions implement conjunction of upward conditions. -/
def PremiseFamily {α β : Type} (F : α → (β → Prop) → Prop) :
    List α → (β → Prop) → Prop
  | [] => fun r => r = (fun _ => False)
  | a :: xs => JoinFamily (F a) (PremiseFamily F xs)

theorem covers_premises {α β : Type} (F : α → (β → Prop) → Prop)
    (ps : List α) (s : β → Prop) :
    Covers (PremiseFamily F ps) s ↔ ∀ p ∈ ps, Covers (F p) s := by
  induction ps with
  | nil =>
    constructor
    · intro _ p hp
      simp at hp
    · intro _
      exact ⟨(fun _ => False), rfl, fun _ h => False.elim h⟩
  | cons a xs ih =>
    change Covers (JoinFamily (F a) (PremiseFamily F xs)) s ↔ _
    rw [covers_join, ih]
    constructor
    · rintro ⟨ha, hx⟩ p hp
      rcases List.mem_cons.mp hp with hp | hp
      · subst p
        exact ha
      · exact hx p hp
    · intro h
      exact ⟨h a (by simp), fun p hp => h p (by simp [hp])⟩

def FamilyRound {α β : Type} (init : α → (β → Prop) → Prop)
    (rule : List α → α → Prop) : Nat → α → (β → Prop) → Prop
  | 0, a => init a
  | n + 1, a => fun r => init a r ∨
      ∃ ps, rule ps a ∧ PremiseFamily (FamilyRound init rule n) ps r

theorem covers_family_round {α β : Type} (init : α → (β → Prop) → Prop)
    (rule : List α → α → Prop) (s : β → Prop) (n : Nat) (a : α) :
    Covers (FamilyRound init rule n a) s ↔
      Grounded (fun v => Covers (init v) s) rule n a := by
  induction n generalizing a with
  | zero => rfl
  | succ n ih =>
    rw [grounded_unroll]
    constructor
    · rintro ⟨r, h, hrs⟩
      change init a r ∨
        (∃ ps, rule ps a ∧ PremiseFamily (FamilyRound init rule n) ps r) at h
      rcases h with hi | ⟨ps, hr, hp⟩
      · exact Or.inl ⟨r, hi, hrs⟩
      · have hc := (covers_premises (FamilyRound init rule n) ps s).mp ⟨r, hp, hrs⟩
        exact Or.inr ⟨ps, hr, fun p hm => (ih p).mp (hc p hm)⟩
    · intro h
      rcases h with ⟨r, hi, hrs⟩ | ⟨ps, hr, hp⟩
      · exact ⟨r, Or.inl hi, hrs⟩
      · have hc := (covers_premises (FamilyRound init rule n) ps s).mpr
          (fun p hm => (ih p).mpr (hp p hm))
        obtain ⟨r, hrp, hrs⟩ := hc
        exact ⟨r, Or.inr ⟨ps, hr, hrp⟩, hrs⟩

/- Antichains with equal upward semantics are extensionally identical.
   This is the bridge from semantic equality to exact set equality;
   incremental Python insertion refinement remains separate. -/
def IsAntichain {β : Type} (F : (β → Prop) → Prop) : Prop :=
  ∀ p q, F p → F q → Included p q → Included q p

theorem antichain_unique {β : Type} (F G : (β → Prop) → Prop)
    (hf : IsAntichain F) (hg : IsAntichain G)
    (same : ∀ s, Covers F s ↔ Covers G s) :
    ∀ p, F p ↔ G p := by
  have forward : ∀ (A B : (β → Prop) → Prop), IsAntichain A →
      (∀ s, Covers A s ↔ Covers B s) → ∀ p, A p → B p := by
    intro A B ha hs p hp
    obtain ⟨q, hq, hqp⟩ := (hs p).mp ⟨p, hp, fun _ h => h⟩
    obtain ⟨r, hr, hrq⟩ := (hs q).mpr ⟨q, hq, fun _ h => h⟩
    have hpr := ha r p hr hp (fun a h => hqp a (hrq a h))
    have eq : q = p := funext (fun a => propext
      ⟨hqp a, fun h => hrq a (hpr a h)⟩)
    rw [eq] at hq
    exact hq
  intro p
  exact ⟨forward F G hf same p, forward G F hg (fun s => (same s).symm) p⟩

theorem bounded_family_semantics {α β : Type}
    (init : α → (β → Prop) → Prop) (rule : List α → α → Prop)
    (xs : List α)
    (outside : ∀ (s : β → Prop) a, a ∉ xs → ∀ n,
      Grounded (fun v => Covers (init v) s) rule (n + 1) a →
      Grounded (fun v => Covers (init v) s) rule n a)
    (s : β → Prop) (a : α) :
    Covers (FamilyRound init rule xs.length a) s ↔
      Closure (fun v => Covers (init v) s) rule a := by
  exact (covers_family_round init rule s xs.length a).trans
    (finite_stabilization _ rule xs (outside s) a).symm

/- Exact branch specification of incremental antichain insertion.
   Predicate-valued sets avoid imposing an enumeration on the universe. -/
noncomputable def InsertFamily {β : Type} (F : (β → Prop) → Prop)
    (c : β → Prop) : (β → Prop) → Prop := by
  classical
  exact if ∃ p, F p ∧ Included p c then F
    else fun p => p = c ∨ (F p ∧ ¬ Included c p)

theorem covers_insert {β : Type} (F : (β → Prop) → Prop)
    (c s : β → Prop) :
    Covers (InsertFamily F c) s ↔ Covers F s ∨ Included c s := by
  classical
  by_cases h : ∃ p, F p ∧ Included p c
  · simp only [InsertFamily, if_pos h]
    constructor
    · intro hp
      exact Or.inl hp
    · intro hp
      rcases hp with hp | hc
      · exact hp
      · obtain ⟨p, hp, hpc⟩ := h
        exact ⟨p, hp, fun a ha => hc a (hpc a ha)⟩
  · simp only [InsertFamily, if_neg h]
    constructor
    · rintro ⟨p, hp, hps⟩
      rcases hp with hp | ⟨hp, _⟩
      · subst p
        exact Or.inr hps
      · exact Or.inl ⟨p, hp, hps⟩
    · intro hc
      rcases hc with ⟨p, hp, hps⟩ | hc
      · by_cases hcp : Included c p
        · exact ⟨c, Or.inl rfl, fun a ha => hps a (hcp a ha)⟩
        · exact ⟨p, Or.inr ⟨hp, hcp⟩, hps⟩
      · exact ⟨c, Or.inl rfl, hc⟩

theorem insert_antichain {β : Type} (F : (β → Prop) → Prop)
    (c : β → Prop) (hf : IsAntichain F) :
    IsAntichain (InsertFamily F c) := by
  classical
  by_cases h : ∃ p, F p ∧ Included p c
  · simpa only [InsertFamily, if_pos h] using hf
  · simp only [InsertFamily, if_neg h]
    intro p q hp hq hpq
    rcases hp with hp | ⟨hp, hcp⟩
    · subst p
      rcases hq with hq | ⟨hq, hcq⟩
      · subst q
        exact fun _ ha => ha
      · exact False.elim (hcq hpq)
    · rcases hq with hq | ⟨hq, hcq⟩
      · subst q
        exact False.elim (h ⟨p, hp, hpq⟩)
      · exact hf p q hp hq hpq

theorem insert_provenance {β : Type} (F : (β → Prop) → Prop)
    (c p : β → Prop) :
    InsertFamily F c p → F p ∨ p = c := by
  classical
  by_cases h : ∃ q, F q ∧ Included q c
  · simp only [InsertFamily, if_pos h]
    exact Or.inl
  · simp only [InsertFamily, if_neg h]
    intro hp
    rcases hp with hp | ⟨hp, _⟩
    · exact Or.inr hp
    · exact Or.inl hp

/- The finite list model corresponds to the predicate specification.
   It models the successful result, not Python's operational tick count. -/
def ListFamily {β : Type} (xs : List (β → Prop)) : (β → Prop) → Prop :=
  fun p => p ∈ xs

noncomputable def ListInsert {β : Type} (xs : List (β → Prop))
    (c : β → Prop) : List (β → Prop) := by
  classical
  exact if ∃ p, p ∈ xs ∧ Included p c then xs
    else c :: xs.filter (fun p => decide (¬ Included c p))

theorem list_insert_refines {β : Type} (xs : List (β → Prop))
    (c p : β → Prop) :
    ListFamily (ListInsert xs c) p ↔ InsertFamily (ListFamily xs) c p := by
  classical
  by_cases h : ∃ q, q ∈ xs ∧ Included q c
  · simp [ListInsert, InsertFamily, ListFamily, h]
  · simp [ListInsert, InsertFamily, ListFamily, h]

theorem list_insert_covers {β : Type} (xs : List (β → Prop))
    (c s : β → Prop) :
    Covers (ListFamily (ListInsert xs c)) s ↔
      Covers (ListFamily xs) s ∨ Included c s := by
  have eq : ListFamily (ListInsert xs c) = InsertFamily (ListFamily xs) c :=
    funext (fun p => propext (list_insert_refines xs c p))
  rw [eq]
  exact covers_insert (ListFamily xs) c s

theorem list_insert_antichain {β : Type} (xs : List (β → Prop))
    (c : β → Prop) (hf : IsAntichain (ListFamily xs)) :
    IsAntichain (ListFamily (ListInsert xs c)) := by
  have eq : ListFamily (ListInsert xs c) = InsertFamily (ListFamily xs) c :=
    funext (fun p => propext (list_insert_refines xs c p))
  rw [eq]
  exact insert_antichain (ListFamily xs) c hf

noncomputable def InsertAll {β : Type} (F : (β → Prop) → Prop) :
    List (β → Prop) → (β → Prop) → Prop
  | [] => F
  | c :: cs => InsertAll (InsertFamily F c) cs

theorem insert_all_antichain {β : Type} (F : (β → Prop) → Prop)
    (cs : List (β → Prop)) (hf : IsAntichain F) :
    IsAntichain (InsertAll F cs) := by
  induction cs generalizing F with
  | nil => exact hf
  | cons c cs ih =>
    exact ih (InsertFamily F c) (insert_antichain F c hf)

theorem covers_insert_all {β : Type} (F : (β → Prop) → Prop)
    (cs : List (β → Prop)) (s : β → Prop) :
    Covers (InsertAll F cs) s ↔
      Covers F s ∨ ∃ p, p ∈ cs ∧ Included p s := by
  induction cs generalizing F with
  | nil => simp [InsertAll]
  | cons c cs ih =>
    change Covers (InsertAll (InsertFamily F c) cs) s ↔ _
    rw [ih, covers_insert]
    constructor
    · intro h
      rcases h with (h | h) | ⟨p, hp, hps⟩
      · exact Or.inl h
      · exact Or.inr ⟨c, by simp, h⟩
      · exact Or.inr ⟨p, by simp [hp], hps⟩
    · intro h
      rcases h with h | ⟨p, hp, hps⟩
      · exact Or.inl (Or.inl h)
      · rcases List.mem_cons.mp hp with hp | hp
        · subst p
          exact Or.inl (Or.inr hps)
        · exact Or.inr ⟨p, hp, hps⟩

/- Computable finite-list representation. Leaf IDs are natural numbers;
   list membership forgets order and multiplicity. No classical decision
   procedure is used by these executable definitions. -/
abbrev LeafList := List Nat
abbrev ExecFamily := List LeafList

def LeafSet (xs : LeafList) : Nat → Prop := fun a => a ∈ xs

def Decode (f : ExecFamily) : (Nat → Prop) → Prop :=
  fun p => ∃ xs, xs ∈ f ∧ p = LeafSet xs

def subsetB : LeafList → LeafList → Bool
  | [], _ => true
  | a :: xs, ys => decide (a ∈ ys) && subsetB xs ys

theorem subsetB_spec (xs ys : LeafList) :
    subsetB xs ys = true ↔ Included (LeafSet xs) (LeafSet ys) := by
  induction xs with
  | nil => simp [subsetB, Included, LeafSet]
  | cons a xs ih =>
    have step : subsetB (a :: xs) ys = true ↔
        a ∈ ys ∧ Included (LeafSet xs) (LeafSet ys) := by
      simp [subsetB, ih]
    rw [step]
    constructor
    · rintro ⟨ha, hx⟩ b hb
      rcases List.mem_cons.mp hb with hb | hb
      · subst b
        exact ha
      · exact hx b hb
    · intro h
      exact ⟨h a (by simp [LeafSet]), fun b hb => h b (by
        change b ∈ a :: xs
        exact List.mem_cons.mpr (Or.inr hb))⟩

def coveredB : ExecFamily → LeafList → Bool
  | [], _ => false
  | p :: ps, s => subsetB p s || coveredB ps s

theorem covers_decode (f : ExecFamily) (s : Nat → Prop) :
    Covers (Decode f) s ↔ ∃ p, p ∈ f ∧ Included (LeafSet p) s := by
  constructor
  · rintro ⟨q, ⟨p, hp, rfl⟩, hqs⟩
    exact ⟨p, hp, hqs⟩
  · rintro ⟨p, hp, hps⟩
    exact ⟨LeafSet p, ⟨p, hp, rfl⟩, hps⟩

theorem coveredB_spec (f : ExecFamily) (s : LeafList) :
    coveredB f s = true ↔ Covers (Decode f) (LeafSet s) := by
  induction f with
  | nil => simp [coveredB, covers_decode]
  | cons p ps ih =>
    have step : coveredB (p :: ps) s = true ↔
        Included (LeafSet p) (LeafSet s) ∨ Covers (Decode ps) (LeafSet s) := by
      simp [coveredB, subsetB_spec, ih]
    rw [step, covers_decode, covers_decode]
    constructor
    · intro h
      rcases h with h | ⟨q, hq, hqs⟩
      · exact ⟨p, by simp, h⟩
      · exact ⟨q, by simp [hq], hqs⟩
    · rintro ⟨q, hq, hqs⟩
      rcases List.mem_cons.mp hq with hq | hq
      · subst q
        exact Or.inl hqs
      · exact Or.inr ⟨q, hq, hqs⟩

def insertExec (f : ExecFamily) (c : LeafList) : ExecFamily :=
  if coveredB f c then f
  else c :: f.filter (fun p => decide (subsetB c p ≠ true))

theorem decode_insertExec (f : ExecFamily) (c : LeafList) (p : Nat → Prop) :
    Decode (insertExec f c) p ↔ InsertFamily (Decode f) (LeafSet c) p := by
  classical
  have dom : (∃ q, Decode f q ∧ Included q (LeafSet c)) ↔
      coveredB f c = true := (coveredB_spec f c).symm
  by_cases h : coveredB f c = true
  · have hd := dom.mpr h
    simp only [insertExec, if_pos h, InsertFamily, if_pos hd]
  · have hd : ¬ (∃ q, Decode f q ∧ Included q (LeafSet c)) :=
      fun hh => h (dom.mp hh)
    simp only [insertExec, if_neg h, InsertFamily, if_neg hd]
    constructor
    · rintro ⟨xs, hxs, rfl⟩
      rcases List.mem_cons.mp hxs with hxs | hxs
      · subst xs
        exact Or.inl rfl
      · have hh : xs ∈ f ∧ ¬ Included (LeafSet c) (LeafSet xs) := by
          simpa [subsetB_spec] using hxs
        exact Or.inr ⟨⟨xs, hh.1, rfl⟩, hh.2⟩
    · intro hp
      rcases hp with hp | ⟨⟨xs, hx, hp⟩, hnot⟩
      · subst p
        exact ⟨c, by simp, rfl⟩
      · subst p
        refine ⟨xs, List.mem_cons.mpr (Or.inr ?_), rfl⟩
        have hh : xs ∈ f ∧ ¬ Included (LeafSet c) (LeafSet xs) := ⟨hx, hnot⟩
        simpa [subsetB_spec] using hh

theorem insertExec_covers (f : ExecFamily) (c : LeafList) (s : Nat → Prop) :
    Covers (Decode (insertExec f c)) s ↔
      Covers (Decode f) s ∨ Included (LeafSet c) s := by
  have eq : Decode (insertExec f c) = InsertFamily (Decode f) (LeafSet c) :=
    funext (fun p => propext (decode_insertExec f c p))
  rw [eq]
  exact covers_insert (Decode f) (LeafSet c) s

theorem insertExec_antichain (f : ExecFamily) (c : LeafList)
    (hf : IsAntichain (Decode f)) :
    IsAntichain (Decode (insertExec f c)) := by
  have eq : Decode (insertExec f c) = InsertFamily (Decode f) (LeafSet c) :=
    funext (fun p => propext (decode_insertExec f c p))
  rw [eq]
  exact insert_antichain (Decode f) (LeafSet c) hf

def pruneInto (f : ExecFamily) : ExecFamily → ExecFamily
  | [] => f
  | c :: cs => pruneInto (insertExec f c) cs

theorem pruneInto_antichain (f cs : ExecFamily) (hf : IsAntichain (Decode f)) :
    IsAntichain (Decode (pruneInto f cs)) := by
  induction cs generalizing f with
  | nil => exact hf
  | cons c cs ih =>
    exact ih (insertExec f c) (insertExec_antichain f c hf)

theorem pruneInto_covers (f cs : ExecFamily) (s : Nat → Prop) :
    Covers (Decode (pruneInto f cs)) s ↔ Covers (Decode f) s ∨ Covers (Decode cs) s := by
  induction cs generalizing f with
  | nil => simp [pruneInto, covers_decode]
  | cons c cs ih =>
    change Covers (Decode (pruneInto (insertExec f c) cs)) s ↔ _
    rw [ih, insertExec_covers]
    constructor
    · intro h
      rcases h with (h | h) | h
      · exact Or.inl h
      · exact Or.inr ((covers_decode _ _).mpr ⟨c, by simp, h⟩)
      · obtain ⟨p, hp, hs⟩ := (covers_decode _ _).mp h
        exact Or.inr ((covers_decode _ _).mpr ⟨p, by simp [hp], hs⟩)
    · intro h
      rcases h with h | h
      · exact Or.inl (Or.inl h)
      · obtain ⟨p, hp, hs⟩ := (covers_decode _ _).mp h
        rcases List.mem_cons.mp hp with hp | hp
        · subst p
          exact Or.inl (Or.inr hs)
        · exact Or.inr ((covers_decode _ _).mpr ⟨p, hp, hs⟩)

/- Pairwise concatenation represents set union. Pruning after each
   join preserves coverage even when lists contain repeated leaf IDs. -/
def rawJoin : ExecFamily → ExecFamily → ExecFamily
  | [], _ => []
  | p :: ps, qs => qs.map (fun q => p ++ q) ++ rawJoin ps qs

theorem rawJoin_mem (f g : ExecFamily) (r : LeafList) :
    r ∈ rawJoin f g ↔ ∃ p q, p ∈ f ∧ q ∈ g ∧ r = p ++ q := by
  induction f with
  | nil => simp [rawJoin]
  | cons p ps ih =>
    simp only [rawJoin, List.mem_append, List.mem_map, ih]
    constructor
    · intro h
      rcases h with ⟨q, hq, heq⟩ | ⟨a, q, ha, hq, heq⟩
      · exact ⟨p, q, by simp, hq, heq.symm⟩
      · exact ⟨a, q, by simp [ha], hq, heq⟩
    · rintro ⟨a, q, ha, hq, heq⟩
      rcases List.mem_cons.mp ha with ha | ha
      · subst a
        exact Or.inl ⟨q, hq, heq.symm⟩
      · exact Or.inr ⟨a, q, ha, hq, heq⟩

theorem rawJoin_covers (f g : ExecFamily) (s : Nat → Prop) :
    Covers (Decode (rawJoin f g)) s ↔
      Covers (Decode f) s ∧ Covers (Decode g) s := by
  simp only [covers_decode]
  constructor
  · rintro ⟨r, hr, hrs⟩
    obtain ⟨p, q, hp, hq, heq⟩ := (rawJoin_mem f g r).mp hr
    subst r
    exact ⟨⟨p, hp, fun a ha => hrs a (List.mem_append.mpr (Or.inl ha))⟩,
      ⟨q, hq, fun a ha => hrs a (List.mem_append.mpr (Or.inr ha))⟩⟩
  · rintro ⟨⟨p, hp, hps⟩, ⟨q, hq, hqs⟩⟩
    refine ⟨p ++ q, (rawJoin_mem f g _).mpr ⟨p, q, hp, hq, rfl⟩, ?_⟩
    intro a ha
    exact (List.mem_append.mp ha).elim (hps a) (hqs a)

def joinExec (f g : ExecFamily) : ExecFamily := pruneInto [] (rawJoin f g)

theorem joinExec_covers (f g : ExecFamily) (s : Nat → Prop) :
    Covers (Decode (joinExec f g)) s ↔
      Covers (Decode f) s ∧ Covers (Decode g) s := by
  unfold joinExec
  rw [pruneInto_covers, rawJoin_covers]
  have h : ¬ Covers (Decode []) s := by simp [covers_decode]
  simp [h]

def premiseExec (f : Nat → ExecFamily) : List Nat → ExecFamily
  | [] => [[]]
  | p :: ps => joinExec (f p) (premiseExec f ps)

theorem premiseExec_covers (f : Nat → ExecFamily) (ps : List Nat) (s : Nat → Prop) :
    Covers (Decode (premiseExec f ps)) s ↔
      ∀ p ∈ ps, Covers (Decode (f p)) s := by
  induction ps with
  | nil =>
    constructor
    · intro _ p hp
      simp at hp
    · intro _
      change Covers (Decode ([[]] : ExecFamily)) s
      apply (covers_decode ([[]] : ExecFamily) s).mpr
      refine ⟨[], ?_, ?_⟩
      · exact List.mem_cons.mpr (Or.inl rfl)
      · intro a ha
        change a ∈ ([] : List Nat) at ha
        simp at ha
  | cons p ps ih =>
    change Covers (Decode (joinExec (f p) (premiseExec f ps))) s ↔ _
    rw [joinExec_covers, ih]
    constructor
    · rintro ⟨hp, hps⟩ a ha
      rcases List.mem_cons.mp ha with ha | ha
      · subst a
        exact hp
      · exact hps a ha
    · intro h
      exact ⟨h p (by simp), fun a ha => h a (by simp [ha])⟩

def alternativesExec (f : Nat → ExecFamily) : List (List Nat) → ExecFamily
  | [] => []
  | ps :: rs => pruneInto (premiseExec f ps) (alternativesExec f rs)

theorem alternativesExec_covers (f : Nat → ExecFamily) (rs : List (List Nat))
    (s : Nat → Prop) :
    Covers (Decode (alternativesExec f rs)) s ↔
      ∃ ps, ps ∈ rs ∧ ∀ p ∈ ps, Covers (Decode (f p)) s := by
  induction rs with
  | nil => simp [alternativesExec, covers_decode]
  | cons ps rs ih =>
    change Covers (Decode (pruneInto (premiseExec f ps) (alternativesExec f rs))) s ↔ _
    rw [pruneInto_covers, premiseExec_covers, ih]
    constructor
    · intro h
      rcases h with h | ⟨qs, hq, hqs⟩
      · exact ⟨ps, by simp, h⟩
      · exact ⟨qs, by simp [hq], hqs⟩
    · rintro ⟨qs, hq, hqs⟩
      rcases List.mem_cons.mp hq with hq | hq
      · subst qs
        exact Or.inl hqs
      · exact Or.inr ⟨qs, hq, hqs⟩

def execRound (init : Nat → ExecFamily) (routes : Nat → List (List Nat)) :
    Nat → Nat → ExecFamily
  | 0, a => init a
  | n + 1, a => pruneInto (alternativesExec (execRound init routes n) (routes a)) (init a)

theorem execRound_covers (init : Nat → ExecFamily) (routes : Nat → List (List Nat))
    (s : Nat → Prop) (n a : Nat) :
    Covers (Decode (execRound init routes n a)) s ↔
      Grounded (fun v => Covers (Decode (init v)) s) (fun ps v => ps ∈ routes v) n a := by
  induction n generalizing a with
  | zero => rfl
  | succ n ih =>
    change Covers (Decode (pruneInto
      (alternativesExec (execRound init routes n) (routes a)) (init a))) s ↔ _
    rw [pruneInto_covers, alternativesExec_covers, grounded_unroll]
    constructor
    · intro h
      rcases h with ⟨ps, hr, hp⟩ | hs
      · exact Or.inr ⟨ps, hr, fun p hm => (ih p).mp (hp p hm)⟩
      · exact Or.inl hs
    · intro h
      rcases h with hs | ⟨ps, hr, hp⟩
      · exact Or.inr hs
      · exact Or.inl ⟨ps, hr, fun p hm => (ih p).mpr (hp p hm)⟩

theorem bounded_execRound (init : Nat → ExecFamily) (routes : Nat → List (List Nat))
    (xs : List Nat) (s : Nat → Prop)
    (outside : ∀ a, a ∉ xs → ∀ n,
      Grounded (fun v => Covers (Decode (init v)) s) (fun ps v => ps ∈ routes v) (n + 1) a →
      Grounded (fun v => Covers (Decode (init v)) s) (fun ps v => ps ∈ routes v) n a)
    (a : Nat) :
    Covers (Decode (execRound init routes xs.length a)) s ↔
      Closure (fun v => Covers (Decode (init v)) s) (fun ps v => ps ∈ routes v) a := by
  exact (execRound_covers init routes s xs.length a).trans
    (finite_stabilization _ _ xs outside a).symm

end RecursiveGapPlanning

#print axioms RecursiveGapPlanning.closure_closed
#print axioms RecursiveGapPlanning.closure_least
#print axioms RecursiveGapPlanning.stable_round_complete
#print axioms RecursiveGapPlanning.covers_pruning
#print axioms RecursiveGapPlanning.covers_join
#print axioms RecursiveGapPlanning.covers_residual
#print axioms RecursiveGapPlanning.residual_cost_lower
#print axioms RecursiveGapPlanning.shortest_drop

#print axioms RecursiveGapPlanning.tally_bound
#print axioms RecursiveGapPlanning.tally_mono
#print axioms RecursiveGapPlanning.tally_strict
#print axioms RecursiveGapPlanning.finite_stabilization
#print axioms RecursiveGapPlanning.grounded_unroll
#print axioms RecursiveGapPlanning.covers_premises
#print axioms RecursiveGapPlanning.covers_family_round
#print axioms RecursiveGapPlanning.antichain_unique
#print axioms RecursiveGapPlanning.bounded_family_semantics

#print axioms RecursiveGapPlanning.covers_insert
#print axioms RecursiveGapPlanning.insert_antichain
#print axioms RecursiveGapPlanning.insert_provenance
#print axioms RecursiveGapPlanning.list_insert_refines
#print axioms RecursiveGapPlanning.list_insert_covers
#print axioms RecursiveGapPlanning.list_insert_antichain
#print axioms RecursiveGapPlanning.insert_all_antichain
#print axioms RecursiveGapPlanning.covers_insert_all

#print axioms RecursiveGapPlanning.subsetB_spec
#print axioms RecursiveGapPlanning.covers_decode
#print axioms RecursiveGapPlanning.coveredB_spec
#print axioms RecursiveGapPlanning.decode_insertExec
#print axioms RecursiveGapPlanning.insertExec_covers
#print axioms RecursiveGapPlanning.insertExec_antichain
#print axioms RecursiveGapPlanning.pruneInto_antichain
#print axioms RecursiveGapPlanning.pruneInto_covers
#print axioms RecursiveGapPlanning.rawJoin_mem
#print axioms RecursiveGapPlanning.rawJoin_covers
#print axioms RecursiveGapPlanning.joinExec_covers
#print axioms RecursiveGapPlanning.premiseExec_covers
#print axioms RecursiveGapPlanning.alternativesExec_covers
#print axioms RecursiveGapPlanning.execRound_covers
#print axioms RecursiveGapPlanning.bounded_execRound
