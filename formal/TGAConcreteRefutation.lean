import TGACoverageEncoding

/-!
Concrete local-premise adapters for finite refutation certificates.
Only kernel reduction of decidable propositions is required.
-/

namespace TGAKernel
open TGACoverage

theorem all_at {α : Type} (xs : List α) (test : α → Bool)
    (h : xs.all test = true) (x : α) (hx : x ∈ xs) : test x = true := by
  induction xs with
  | nil => simp at hx
  | cons y ys ih =>
    have hh : test y = true := by
      cases he : test y with
      | false => simp [List.all, he] at h
      | true => rfl
    have ht : ys.all test = true := by
      simpa [List.all, hh] using h
    cases List.mem_cons.mp hx with
    | inl eq =>
      subst x
      exact hh
    | inr hm => exact ih ht hm

theorem checked_conflict {n : Nat} (cnf : List (Clause n))
    (p clause : Clause n) (hc : clause ∈ cnf)
    (h : clause.all (fun lit => decide ((lit.1, !lit.2) ∈ p)) = true) :
    Refutation cnf p := by
  apply Refutation.conflict (clause := clause) hc
  intro lit hm
  -- Expose the decidable list membership before using of_decide_eq_true.
  -- Falsified is an abstract proposition, not a registered decidable predicate.
  change (lit.1, !lit.2) ∈ p
  exact of_decide_eq_true (all_at clause _ h lit hm)

theorem checked_unit {n : Nat} (cnf : List (Clause n))
    (p clause : Clause n) (lit : Literal n) (hc : clause ∈ cnf)
    (h : clause.all (fun x => decide (x = lit ∨ (x.1, !x.2) ∈ p)) = true)
    (child : Refutation cnf (lit :: p)) : Refutation cnf p := by
  apply Refutation.unit (clause := clause) (lit := lit) hc _ child
  intro x hm hn
  have hlocal : x = lit ∨ (x.1, !x.2) ∈ p :=
    of_decide_eq_true (all_at clause _ h x hm)
  exact hlocal.resolve_left hn

end TGAKernel

#print axioms TGAKernel.all_at
#print axioms TGAKernel.checked_conflict
#print axioms TGAKernel.checked_unit
