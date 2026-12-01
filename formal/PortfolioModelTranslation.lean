import PortfolioExecutableCertificate

namespace PortfolioModelTranslation
open PortfolioExecutableCertificate

/-- Executable disjointness for finite lists of record IDs. -/
def noHit (withdrawal : List Nat) : List Nat → Bool
  | [] => true
  | r :: rs => decide (r ∉ withdrawal) && noHit withdrawal rs

theorem noHit_iff (withdrawal support : List Nat) :
    noHit withdrawal support = true ↔
      ∀ r ∈ support, r ∉ withdrawal := by
  induction support with
  | nil => simp [noHit]
  | cons r rs ih =>
    have split :
        noHit withdrawal (r :: rs) = true ↔
          r ∉ withdrawal ∧ noHit withdrawal rs = true := by
      simp [noHit]
    rw [split, ih]
    constructor
    · intro h x hx
      rcases List.mem_cons.mp hx with he | ht
      · subst x
        exact h.1
      · exact h.2 x ht
    · intro h
      refine ⟨h r (by simp), ?_⟩
      intro x hx
      exact h x (List.mem_cons_of_mem r hx)

def compileScenario (routes : List Nat) (support : Nat → List Nat)
    (withdrawal : List Nat) (weight : Nat) : Scenario :=
  ⟨weight, routes.filter (fun r => noHit withdrawal (support r))⟩

theorem translated_membership (routes : List Nat) (support : Nat → List Nat)
    (withdrawal : List Nat) (weight r : Nat) :
    r ∈ (compileScenario routes support withdrawal weight).live ↔
      r ∈ routes ∧ ∀ d ∈ support r, d ∉ withdrawal := by
  change r ∈ routes.filter (fun q => noHit withdrawal (support q)) ↔ _
  rw [List.mem_filter, noHit_iff]

#print axioms noHit_iff
#print axioms translated_membership
end PortfolioModelTranslation
