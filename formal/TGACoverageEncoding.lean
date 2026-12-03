/-!
Signed coverage clauses over finite selectable leaves. This does not verify
the Python signed-integer serialization or the DPLL implementation.
-/
namespace TGACoverage

abbrev Literal (n : Nat) := Fin n × Bool
abbrev Clause (n : Nat) := List (Literal n)

def SatClause {n : Nat} (s : Fin n → Bool) (clause : Clause n) : Prop :=
  ∃ lit, lit ∈ clause ∧ s lit.1 = lit.2

def SatCNF {n : Nat} (s : Fin n → Bool) (clauses : List (Clause n)) : Prop :=
  ∀ clause, clause ∈ clauses → SatClause s clause

def encode {n : Nat} (C B : List (List (Fin n))) : List (Clause n) :=
  C.map (fun c => c.map (fun x => (x, false))) ++
    B.map (fun b => b.map (fun x => (x, true)))

theorem mapped_clause_iff {n : Nat} (s : Fin n → Bool)
    (xs : List (Fin n)) (p : Bool) :
    SatClause s (xs.map (fun x => (x,p))) ↔
      ∃ x, x ∈ xs ∧ s x = p := by
  constructor
  · intro ⟨lit, hm, hv⟩
    obtain ⟨x, hx, he⟩ := List.mem_map.mp hm
    subst lit
    exact ⟨x, hx, hv⟩
  · intro ⟨x, hx, hv⟩
    exact ⟨(x,p), List.mem_map.mpr ⟨x,hx,rfl⟩, hv⟩

theorem encoded_cnf_iff {n : Nat} (s : Fin n → Bool)
    (C B : List (List (Fin n))) :
    SatCNF s (encode C B) ↔
      (∀ c, c ∈ C → ∃ x, x ∈ c ∧ s x = false) ∧
      (∀ b, b ∈ B → ∃ x, x ∈ b ∧ s x = true) := by
  constructor
  · intro h
    constructor
    · intro c hc
      apply (mapped_clause_iff s c false).mp
      apply h
      exact List.mem_append.mpr (Or.inl (List.mem_map.mpr ⟨c,hc,rfl⟩))
    · intro b hb
      apply (mapped_clause_iff s b true).mp
      apply h
      exact List.mem_append.mpr (Or.inr (List.mem_map.mpr ⟨b,hb,rfl⟩))
  · intro h clause hm
    change clause ∈ C.map (fun c => c.map (fun x => (x,false))) ++
      B.map (fun b => b.map (fun x => (x,true))) at hm
    cases List.mem_append.mp hm with
    | inl hc =>
      obtain ⟨c, hmem, he⟩ := List.mem_map.mp hc
      subst clause
      exact (mapped_clause_iff s c false).mpr (h.left c hmem)
    | inr hb =>
      obtain ⟨b, hmem, he⟩ := List.mem_map.mp hb
      subst clause
      exact (mapped_clause_iff s b true).mpr (h.right b hmem)

theorem opposite_iff_not_all {n : Nat} (s : Fin n → Bool)
    (xs : List (Fin n)) (p : Bool) :
    (∃ x, x ∈ xs ∧ s x = !p) ↔ ¬ (∀ x, x ∈ xs → s x = p) := by
  constructor
  · intro ⟨x, hx, hv⟩ hall
    have he := hall x hx
    cases p <;> simp_all
  · intro hn
    apply Classical.byContradiction
    intro hnone
    apply hn
    intro x hx
    cases hp : p <;> cases hs : s x
    · rfl
    · exact False.elim (hnone ⟨x,hx,by simp [hp,hs]⟩)
    · exact False.elim (hnone ⟨x,hx,by simp [hp,hs]⟩)
    · rfl

theorem coverage_encoding_iff {n : Nat} (s : Fin n → Bool)
    (C B : List (List (Fin n))) :
    SatCNF s (encode C B) ↔
      (∀ c, c ∈ C → ¬ (∀ x, x ∈ c → s x = true)) ∧
      (∀ b, b ∈ B → ¬ (∀ x, x ∈ b → s x = false)) := by
  rw [encoded_cnf_iff]
  constructor
  · intro h
    exact ⟨fun c hc => (opposite_iff_not_all s c true).mp (h.left c hc),
           fun b hb => (opposite_iff_not_all s b false).mp (h.right b hb)⟩
  · intro h
    exact ⟨fun c hc => (opposite_iff_not_all s c true).mpr (h.left c hc),
           fun b hb => (opposite_iff_not_all s b false).mpr (h.right b hb)⟩

-- Partial assignments are conjunctions of signed literals.
def Agrees {n : Nat} (s : Fin n → Bool) (p : Clause n) : Prop :=
  ∀ lit, lit ∈ p → s lit.1 = lit.2

def Falsified {n : Nat} (p : Clause n) (lit : Literal n) : Prop :=
  (lit.1, !lit.2) ∈ p

def UnsatUnder {n : Nat} (cnf : List (Clause n)) (p : Clause n) : Prop :=
  ∀ s, Agrees s p → ¬ SatCNF s cnf

theorem falsified_not_true {n : Nat} (s : Fin n → Bool)
    (p : Clause n) (lit : Literal n) (ha : Agrees s p)
    (hf : Falsified p lit) : s lit.1 ≠ lit.2 := by
  have h := ha (lit.1, !lit.2) hf
  intro he
  have impossible : lit.2 = !lit.2 := he.symm.trans h
  cases hb : lit.2 <;> simp [hb] at impossible

theorem conflict_unsat {n : Nat} (cnf : List (Clause n)) (p clause : Clause n)
    (hc : clause ∈ cnf) (hf : ∀ lit, lit ∈ clause → Falsified p lit) :
    UnsatUnder cnf p := by
  intro s ha hs
  obtain ⟨lit, hm, ht⟩ := hs clause hc
  exact falsified_not_true s p lit ha (hf lit hm) ht

theorem unit_unsat {n : Nat} (cnf : List (Clause n)) (p clause : Clause n)
    (unit : Literal n) (hc : clause ∈ cnf)
    (hf : ∀ lit, lit ∈ clause → lit ≠ unit → Falsified p lit)
    (hu : UnsatUnder cnf (unit :: p)) : UnsatUnder cnf p := by
  intro s ha hs
  obtain ⟨lit, hm, ht⟩ := hs clause hc
  have eq : lit = unit := by
    apply Classical.byContradiction
    intro hn
    exact falsified_not_true s p lit ha (hf lit hm hn) ht
  subst lit
  apply hu s _ hs
  intro x hx
  cases List.mem_cons.mp hx with
  | inl he =>
    subst x
    exact ht
  | inr hp => exact ha x hp

theorem split_unsat {n : Nat} (cnf : List (Clause n)) (p : Clause n)
    (x : Fin n) (hf : UnsatUnder cnf ((x,false) :: p))
    (ht : UnsatUnder cnf ((x,true) :: p)) : UnsatUnder cnf p := by
  intro s ha hs
  have extend : ∀ b : Bool, s x = b → Agrees s ((x,b) :: p) := by
    intro b hb lit hm
    cases List.mem_cons.mp hm with
    | inl he =>
      subst lit
      exact hb
    | inr hp => exact ha lit hp
  cases he : s x
  · exact hf s (extend false he) hs
  · exact ht s (extend true he) hs

-- Finite refutations are proof trees built from the checked local rules.
-- The type carries the exact formula and partial-assignment index.
inductive Refutation {n : Nat} (cnf : List (Clause n)) : Clause n → Prop where
  | conflict {p clause : Clause n} :
      clause ∈ cnf → (∀ lit, lit ∈ clause → Falsified p lit) →
      Refutation cnf p
  | unit {p clause : Clause n} {lit : Literal n} :
      clause ∈ cnf → (∀ x, x ∈ clause → x ≠ lit → Falsified p x) →
      Refutation cnf (lit :: p) → Refutation cnf p
  | split {p : Clause n} {x : Fin n} :
      Refutation cnf ((x,false) :: p) →
      Refutation cnf ((x,true) :: p) → Refutation cnf p

theorem refutation_sound {n : Nat} (cnf : List (Clause n)) (p : Clause n)
    (h : Refutation cnf p) : UnsatUnder cnf p := by
  induction h with
  | @conflict p clause hc hf =>
    exact conflict_unsat cnf p clause hc hf
  | @unit p clause lit hc hf _ ih =>
    exact unit_unsat cnf p clause lit hc hf ih
  | @split p x _ _ ihFalse ihTrue =>
    exact split_unsat cnf p x ihFalse ihTrue

theorem root_refutation_unsat {n : Nat} (cnf : List (Clause n))
    (h : Refutation cnf []) : ¬ ∃ s, SatCNF s cnf := by
  intro ⟨s, hs⟩
  have ha : Agrees s ([] : Clause n) := by
    intro lit hm
    simp at hm
  exact refutation_sound cnf [] h s ha hs

theorem root_refutation_no_uncovered {n : Nat} (C B : List (List (Fin n)))
    (h : Refutation (encode C B) []) :
    ¬ ∃ s : Fin n → Bool,
      (∀ c, c ∈ C → ¬ (∀ x, x ∈ c → s x = true)) ∧
      (∀ b, b ∈ B → ¬ (∀ x, x ∈ b → s x = false)) := by
  intro ⟨s, hs⟩
  exact root_refutation_unsat (encode C B) h
    ⟨s, (coverage_encoding_iff s C B).mpr hs⟩

end TGACoverage

#print axioms TGACoverage.mapped_clause_iff
#print axioms TGACoverage.encoded_cnf_iff
#print axioms TGACoverage.opposite_iff_not_all
#print axioms TGACoverage.coverage_encoding_iff

#print axioms TGACoverage.falsified_not_true
#print axioms TGACoverage.conflict_unsat
#print axioms TGACoverage.unit_unsat
#print axioms TGACoverage.split_unsat

#print axioms TGACoverage.refutation_sound
#print axioms TGACoverage.root_refutation_unsat
#print axioms TGACoverage.root_refutation_no_uncovered
