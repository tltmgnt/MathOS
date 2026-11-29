import Mathlib

namespace MathOS.PersistentRealCAD

/-- A superseded lease token cannot satisfy the publication guard. -/
theorem stale_token_rejected {Token : Type*} (old current : Token)
    (h : old ≠ current) (live : Prop) : ¬ (old = current ∧ live) :=
  fun hc => h hc.1

/-- An expired lease cannot satisfy the strict deadline guard. -/
theorem expired_lease_rejected (now deadline : ℝ) (h : deadline ≤ now) :
    ¬ now < deadline := not_lt_of_ge h

/-- Independently valid sibling evidence combines without changing either result. -/
theorem sibling_evidence (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q :=
  ⟨hp,hq⟩

/-- Verified child evidence over a covering family proves a universal parent. -/
theorem universal_assembly {ι α : Type*} (C : ι → α → Prop) (P : α → Prop)
    (cover : ∀ x, ∃ i, C i x) (child : ∀ i x, C i x → P x) :
    ∀ x, P x := by
  intro x
  obtain ⟨i,hi⟩ := cover x
  exact child i x hi

/-- An admitted existential child proves its parent. -/
theorem existential_assembly {α : Type*} (P : α → Prop) (x : α)
    (h : P x) : ∃ y, P y := ⟨x,h⟩

/-- A replay obligation, not a stored completion flag, transfers truth. -/
theorem replay_admission (stored certified : Prop)
    (replay : stored ↔ certified) (h : stored) : certified :=
  replay.mp h

end MathOS.PersistentRealCAD

#print axioms MathOS.PersistentRealCAD.stale_token_rejected
#print axioms MathOS.PersistentRealCAD.expired_lease_rejected
#print axioms MathOS.PersistentRealCAD.sibling_evidence
#print axioms MathOS.PersistentRealCAD.universal_assembly
#print axioms MathOS.PersistentRealCAD.existential_assembly
#print axioms MathOS.PersistentRealCAD.replay_admission
