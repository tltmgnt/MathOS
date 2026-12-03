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

end TGACoverage

#print axioms TGACoverage.mapped_clause_iff
#print axioms TGACoverage.encoded_cnf_iff
#print axioms TGACoverage.opposite_iff_not_all
#print axioms TGACoverage.coverage_encoding_iff
