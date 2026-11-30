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

end RecursiveGapPlanning

#print axioms RecursiveGapPlanning.closure_closed
#print axioms RecursiveGapPlanning.closure_least
#print axioms RecursiveGapPlanning.stable_round_complete
#print axioms RecursiveGapPlanning.covers_pruning
#print axioms RecursiveGapPlanning.covers_join
#print axioms RecursiveGapPlanning.covers_residual
#print axioms RecursiveGapPlanning.residual_cost_lower
#print axioms RecursiveGapPlanning.shortest_drop
