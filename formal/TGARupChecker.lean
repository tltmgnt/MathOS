import TGAConcreteRefutation

/-!
Executable checking of explicit unit propagation and reverse unit propagation
(RUP) witnesses. This is a soundness theorem for the Lean checker, not a
refinement theorem for the Python witness-discovery algorithm or DIMACS parser.
All clauses are retained: deletion hints need not enter this checker.
-/

namespace TGARup
open TGACoverage TGAKernel

inductive UPStep (n : Nat) where
  | unit (row : Clause n) (lit : Literal n)
  | conflict (row : Clause n)
  | clash (lit : Literal n)

def checkUP {n : Nat} (cnf : List (Clause n)) (p : Clause n)
    (steps : List (UPStep n)) : Bool :=
  match steps with
  | [] => false
  | .unit row lit :: rest =>
    if row ∈ cnf then
      if row.all (fun x => decide (x = lit ∨ (x.1, !x.2) ∈ p)) = true then
        checkUP cnf (lit :: p) rest
      else false
    else false
  | .conflict row :: [] =>
    if row ∈ cnf then
      row.all (fun x => decide ((x.1, !x.2) ∈ p))
    else false
  | .clash lit :: [] =>
    decide (lit ∈ p ∧ (lit.1, !lit.2) ∈ p)
  | _ => false

theorem checkUP_sound {n : Nat} (cnf : List (Clause n))
    (p : Clause n) (steps : List (UPStep n))
    (h : checkUP cnf p steps = true) : UnsatUnder cnf p := by
  induction steps generalizing p with
  | nil => simp [checkUP] at h
  | cons step rest ih =>
    cases step with
    | unit row lit =>
      by_cases hc : row ∈ cnf
      · by_cases hf : row.all (fun x => decide (x = lit ∨ (x.1, !x.2) ∈ p)) = true
        · have ht : checkUP cnf (lit :: p) rest = true := by
            simpa only [checkUP, if_pos hc, if_pos hf] using h
          apply unit_unsat cnf p row lit hc _ (ih (lit :: p) ht)
          intro x hm hn
          have hl : x = lit ∨ (x.1, !x.2) ∈ p :=
            of_decide_eq_true (all_at row _ hf x hm)
          exact hl.resolve_left hn
        · have impossible : false = true := by
            simpa only [checkUP, if_pos hc, if_neg hf] using h
          cases impossible
      · simp [checkUP, hc] at h
    | conflict row =>
      cases rest with
      | nil =>
        by_cases hc : row ∈ cnf
        · have hf : row.all (fun x => decide ((x.1, !x.2) ∈ p)) = true := by
            simpa only [checkUP, if_pos hc] using h
          exact refutation_sound cnf p (checked_conflict cnf p row hc hf)
        · simp [checkUP, hc] at h
      | cons next tail => simp [checkUP] at h
    | clash lit =>
      cases rest with
      | nil =>
        have hl : lit ∈ p ∧ (lit.1, !lit.2) ∈ p :=
          of_decide_eq_true (by simpa only [checkUP] using h)
        intro s ha hs
        exact falsified_not_true s p lit ha hl.right (ha lit hl.left)
      | cons next tail => simp [checkUP] at h

def negate {n : Nat} (row : Clause n) : Clause n :=
  row.map (fun lit => (lit.1, !lit.2))

def checkRUP {n : Nat} (cnf : List (Clause n)) (row : Clause n)
    (trace : List (UPStep n)) : Bool :=
  checkUP cnf (negate row) trace

theorem checkRUP_sound {n : Nat} (cnf : List (Clause n)) (row : Clause n)
    (trace : List (UPStep n)) (h : checkRUP cnf row trace = true) :
    ∀ s : Fin n → Bool, SatCNF s cnf → SatClause s row := by
  intro s hs
  apply Classical.byContradiction
  intro hn
  have ha : Agrees s (negate row) := by
    intro lit hm
    change lit ∈ row.map (fun x => (x.1, !x.2)) at hm
    obtain ⟨x, hx, he⟩ := List.mem_map.mp hm
    subst lit
    change s x.1 = !x.2
    have hd : s x.1 ≠ x.2 := fun hv => hn ⟨x,hx,hv⟩
    cases hb : x.2 <;> cases hv : s x.1 <;> simp_all
  exact checkUP_sound cnf (negate row) trace h s ha hs

structure Addition (n : Nat) where
  row : Clause n
  trace : List (UPStep n)

def checkDRUP {n : Nat} (cnf : List (Clause n))
    (additions : List (Addition n)) (finish : List (UPStep n)) : Bool :=
  match additions with
  | [] => checkUP cnf [] finish
  | a :: rest =>
    if checkRUP cnf a.row a.trace = true then
      checkDRUP (a.row :: cnf) rest finish
    else false

theorem checkDRUP_sound {n : Nat} (cnf : List (Clause n))
    (additions : List (Addition n)) (finish : List (UPStep n))
    (h : checkDRUP cnf additions finish = true) : ¬ ∃ s, SatCNF s cnf := by
  induction additions generalizing cnf with
  | nil =>
    have ht : checkUP cnf [] finish = true := by
      simpa only [checkDRUP] using h
    intro ⟨s, hs⟩
    have ha : Agrees s ([] : Clause n) := by
      intro lit hm
      simp at hm
    exact checkUP_sound cnf [] finish ht s ha hs
  | cons a rest ih =>
    by_cases hr : checkRUP cnf a.row a.trace = true
    · have ht : checkDRUP (a.row :: cnf) rest finish = true := by
        simpa only [checkDRUP, if_pos hr] using h
      intro ⟨s, hs⟩
      apply ih (a.row :: cnf) ht
      refine ⟨s, ?_⟩
      intro row hm
      cases List.mem_cons.mp hm with
      | inl he =>
        subst row
        exact checkRUP_sound cnf a.row a.trace hr s hs
      | inr hm => exact hs row hm
    · simp [checkDRUP, hr] at h

-- Nontrivial RUP addition: assume not x, derive y, contradict x or not y.
def exampleCNF : List (Clause 2) :=
  [[(0,true),(1,true)], [(0,true),(1,false)],
   [(0,false),(1,true)], [(0,false),(1,false)]]

def exampleAdditions : List (Addition 2) :=
  [⟨[(0,true)], [.unit [(0,true),(1,true)] (1,true),
                  .conflict [(0,true),(1,false)]]⟩]

def exampleFinish : List (UPStep 2) :=
  [.unit [(0,true)] (0,true), .unit [(0,false),(1,true)] (1,true),
   .conflict [(0,false),(1,false)]]

theorem concrete_drup : ¬ ∃ s : Fin 2 → Bool, SatCNF s exampleCNF :=
  checkDRUP_sound exampleCNF exampleAdditions exampleFinish (by decide)

theorem tautological_addition :
    checkRUP ([] : List (Clause 1)) [(0,true),(0,false)] [.clash (0,true)] = true := by decide

theorem reject_false_addition :
    checkRUP ([[(0,true)]] : List (Clause 1)) [] [.conflict [(0,true)]] = false := by decide

theorem reject_missing_clause :
    checkUP ([] : List (Clause 1)) [] [.conflict []] = false := by decide

theorem reject_trailing_step :
    checkUP ([[]] : List (Clause 1)) [] [.conflict [], .conflict []] = false := by decide

theorem reject_missing_finish :
    checkDRUP ([[]] : List (Clause 1)) [] [] = false := by decide

end TGARup

#print axioms TGARup.checkUP_sound
#print axioms TGARup.checkRUP_sound
#print axioms TGARup.checkDRUP_sound
#print axioms TGARup.concrete_drup
#print axioms TGARup.tautological_addition
#print axioms TGARup.reject_false_addition
#print axioms TGARup.reject_missing_clause
#print axioms TGARup.reject_trailing_step
#print axioms TGARup.reject_missing_finish
