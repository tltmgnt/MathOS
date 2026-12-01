import Lean

namespace PortfolioCapacityAllocation

/-- Capacity tables are functions on natural budgets. The finite max
    includes every allocation of i units to the first component. -/
def splitMax (f g : Nat → Nat) (k : Nat) : Nat → Nat
  | 0 => f 0 + g k
  | n + 1 => max (f (n + 1) + g (k - (n + 1))) (splitMax f g k n)

theorem splitMax_bounds (f g : Nat → Nat) (k n i : Nat)
    (hi : i ≤ n) : f i + g (k - i) ≤ splitMax f g k n := by
  induction n with
  | zero =>
    have hz : i = 0 := by omega
    subst i
    simp [splitMax]
  | succ n ih =>
    by_cases he : i = n + 1
    · subst i
      simp only [splitMax]
      omega
    · have hn : i ≤ n := by omega
      have h := ih hn
      simp only [splitMax]
      omega

def allocationBound : List (Nat → Nat) → Nat → Nat
  | [], _ => 0
  | f :: fs, k => splitMax f (allocationBound fs) k k

/-- A feasible allocation records its used capacity and additive score.
    The score decomposition and local table bounds are separate premises. -/
inductive Allocation : List (Nat → Nat) → Nat → Nat → Prop
  | nil : Allocation [] 0 0
  | cons (f : Nat → Nat) (fs : List (Nat → Nat))
      (i used value : Nat) (tail : Allocation fs used value) :
      Allocation (f :: fs) (i + used) (f i + value)

theorem allocation_bound_sound (fs : List (Nat → Nat)) (used value k : Nat)
    (h : Allocation fs used value) (hk : used ≤ k) :
    value ≤ allocationBound fs k := by
  induction h generalizing k with
  | nil => simp [allocationBound]
  | cons f fs i used value tail ih =>
    have hi : i ≤ k := by omega
    have hu : used ≤ k - i := by omega
    have ht := ih (k := k - i) hu
    change f i + value ≤ splitMax f (allocationBound fs) k k
    exact Nat.le_trans (Nat.add_le_add_left ht (f i))
      (splitMax_bounds f (allocationBound fs) k k i hi)

#print axioms splitMax_bounds
#print axioms allocation_bound_sound
end PortfolioCapacityAllocation
