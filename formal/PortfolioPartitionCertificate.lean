import PortfolioBranchPruning

namespace PortfolioPartitionCertificate
open PortfolioExecutableCertificate PortfolioBranchPruning

inductive Tree where
  | leaf (cap upper : Nat)
  | split (incl excl : Tree)

def pickRoutes (pick : Nat → Bool) : List Nat → List Nat
  | [] => []
  | r :: rs => if pick r then r :: pickRoutes pick rs else pickRoutes pick rs

theorem pick_mem (pick : Nat → Bool) (rs : List Nat) :
    ∀ r ∈ pickRoutes pick rs, r ∈ rs := by
  induction rs with
  | nil => simp [pickRoutes]
  | cons a rs ih =>
    intro r hr
    cases hp : pick a with
    | false =>
      have ht : r ∈ pickRoutes pick rs := by simpa [pickRoutes, hp] using hr
      exact List.mem_cons_of_mem a (ih r ht)
    | true =>
      have ht : r ∈ a :: pickRoutes pick rs := by simpa [pickRoutes, hp] using hr
      rcases List.mem_cons.mp ht with he | ht
      · subst r
        simp
      · exact List.mem_cons_of_mem a (ih r ht)

def treeCheck (m : Model) (k bound : Nat) (fixed remaining : List Nat) :
    Tree → Bool
  | .leaf cap upper =>
    branchCheck m k ⟨fixed, remaining, cap, upper⟩ && decide (upper ≤ bound)
  | .split incl excl =>
    match remaining with
    | [] => false
    | r :: rs =>
      decide (fixed.length < k) &&
        (treeCheck m k bound (fixed ++ [r]) rs incl &&
         treeCheck m k bound fixed rs excl)

/-- Every mask of the remaining routes follows exactly one child at each split.
    This theorem covers unvisited leaves as well as pruned leaves. -/
theorem tree_sound (m : Model) (k bound : Nat) (pick : Nat → Bool)
    (t : Tree) (fixed remaining : List Nat)
    (h : treeCheck m k bound fixed remaining t = true)
    (hlen : fixed.length + (pickRoutes pick remaining).length ≤ k) :
    score m (fixed ++ pickRoutes pick remaining) ≤ bound := by
  induction t generalizing fixed remaining with
  | leaf cap upper =>
    have hh : branchCheck m k ⟨fixed, remaining, cap, upper⟩ = true ∧
        upper ≤ bound := by
      simpa [treeCheck] using h
    exact Nat.le_trans
      (branch_check_sound m k ⟨fixed, remaining, cap, upper⟩ hh.1
        (pickRoutes pick remaining) hlen (pick_mem pick remaining)) hh.2
  | split incl excl ihI ihE =>
    cases remaining with
    | nil => simp [treeCheck] at h
    | cons r rs =>
      have hh : fixed.length < k ∧
          (treeCheck m k bound (fixed ++ [r]) rs incl = true ∧
           treeCheck m k bound fixed rs excl = true) := by
        simpa [treeCheck] using h
      cases hp : pick r with
      | false =>
        have hl : fixed.length + (pickRoutes pick rs).length ≤ k := by
          simpa [pickRoutes, hp] using hlen
        simpa [pickRoutes, hp] using ihE fixed rs hh.2.2 hl
      | true =>
        have hl : (fixed ++ [r]).length + (pickRoutes pick rs).length ≤ k := by
          simp [pickRoutes, hp] at hlen
          simp only [List.length_append, List.length_cons, List.length_nil]
          omega
        have hs := ihI (fixed ++ [r]) rs hh.2.1 hl
        simpa [pickRoutes, hp, List.append_assoc] using hs

def checkGlobal (m : Model) (k lower upper : Nat)
    (selected : List Nat) (t : Tree) : Bool :=
  let witness := pickRoutes (fun r => selected.contains r) m.routes
  decide (witness.length ≤ k) &&
    (decide (score m witness = lower) &&
     treeCheck m k upper [] m.routes t)

theorem global_sound (m : Model) (k lower upper : Nat)
    (selected : List Nat) (t : Tree)
    (h : checkGlobal m k lower upper selected t = true) :
    (∃ pick : Nat → Bool, (pickRoutes pick m.routes).length ≤ k ∧
      score m (pickRoutes pick m.routes) = lower) ∧
    (∀ pick : Nat → Bool, (pickRoutes pick m.routes).length ≤ k →
      score m (pickRoutes pick m.routes) ≤ upper) := by
  have hh : (pickRoutes (fun r => selected.contains r) m.routes).length ≤ k ∧
      (score m (pickRoutes (fun r => selected.contains r) m.routes) = lower ∧
       treeCheck m k upper [] m.routes t = true) := by
    simpa [checkGlobal] using h
  refine ⟨⟨fun r => selected.contains r, hh.1, hh.2.1⟩, ?_⟩
  intro pick hk
  have hl : ([] : List Nat).length + (pickRoutes pick m.routes).length ≤ k := by
    simpa using hk
  simpa using tree_sound m k upper pick t [] m.routes hh.2.2 hl

#print axioms tree_sound
#print axioms global_sound
end PortfolioPartitionCertificate
