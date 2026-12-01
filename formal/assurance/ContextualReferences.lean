import ContextualProofPlanning

/- Independent reference shapes and scope controls for exact #550 sources.
   Candidate only: requires trusted pinned Lean 4.14.0 compilation.
   This is not the Python translation or search completeness theorem. -/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance.Contextual
open ContextualProofPlanning

theorem conditional_reference {α : Type} (P : α → Prop)
    (hs : List α) (q : Prop) :
    Discharge P hs q ↔ ((∀ a, a ∈ hs → P a) → q) :=
  discharge_iff P hs q

theorem record_application_reference {α : Type} (P : α → Prop)
    (rs hs : List α) (q : Prop)
    (proof : Discharge P (rs ++ hs) q)
    (available : ∀ r, r ∈ rs → P r)
    (localFacts : ∀ h, h ∈ hs → P h) : q :=
  (conditional_reference P hs q).mp
    (discharge_records P rs hs q proof available) localFacts

-- Conditional proof cannot certify an unproved local assumption.
theorem no_assumption_promotion : ¬ ((False → False) → False) :=
  fun promote => promote (fun h => h)

-- A curried goal may be a proposition even if its domain is a type,
-- not a proposition. Checking only the whole goal's sort is insufficient
-- to enforce the intended proposition-only context contract.
theorem nonprop_domain_conditional : Nat → True := fun _ => True.intro

end MathOS.Assurance.Contextual

#print axioms MathOS.Assurance.Contextual.conditional_reference
#print axioms MathOS.Assurance.Contextual.record_application_reference
#print axioms MathOS.Assurance.Contextual.no_assumption_promotion
#print axioms MathOS.Assurance.Contextual.nonprop_domain_conditional
