import Mathlib

namespace MathOS.DistributedCAD

/-- A disjoint split preserves a counted total. -/
theorem split_count (total left right : Nat) (h : total = left+right) :
    left+right=total := h.symm

/-- If the disjoint intervals account for every root, none are omitted. -/
theorem cover_count (total accounted missing : Nat)
    (h : total=accounted+missing) (hc : accounted=total) : missing=0 := by
  omega

/-- Finishing an interval preserves the sum of the two frontier counts. -/
theorem finish_count (pending finished : Nat) (h : 0 < pending) :
    (pending-1)+(finished+1)=pending+finished := by omega

/-- A lease token and expiry must both match. -/
theorem lease_guard {T : Type*} (current supplied : T) (now endTime : ℝ)
    (h : current ≠ supplied ∨ endTime ≤ now) :
    ¬ (current=supplied ∧ now<endTime) := by
  rintro ⟨ht,he⟩
  rcases h with hn | hd
  · exact hn ht
  · exact (not_lt_of_ge hd) he

/-- Replay against the same exact problem transfers an independently established proposition. -/
theorem replay_transfer (P Q : Prop) (h : P ↔ Q) (hp : P) : Q :=
  h.mp hp

/-- Context truth does not replace evidence for the target proposition. -/
theorem independent_admission (context target : Prop)
    (hc : context) (ht : target) : context ∧ target := ⟨hc,ht⟩

end MathOS.DistributedCAD

#print axioms MathOS.DistributedCAD.split_count
#print axioms MathOS.DistributedCAD.cover_count
#print axioms MathOS.DistributedCAD.finish_count
#print axioms MathOS.DistributedCAD.lease_guard
#print axioms MathOS.DistributedCAD.replay_transfer
#print axioms MathOS.DistributedCAD.independent_admission
