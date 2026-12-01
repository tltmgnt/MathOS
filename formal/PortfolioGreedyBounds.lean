import Lean

/- Integer-scaled residual recurrence, conditional on the one-step premise.
   No executable refinement or real-exponential theorem is asserted. -/
namespace PortfolioGreedyBounds

theorem residual_power_bound (k : Nat) (gap : Nat → Nat)
    (step : ∀ t, k * gap (t + 1) ≤ (k - 1) * gap t) :
    ∀ t, k ^ t * gap t ≤ (k - 1) ^ t * gap 0 := by
  intro t
  induction t with
  | zero => simp
  | succ t ih =>
    calc
      k ^ (t + 1) * gap (t + 1) =
          k ^ t * (k * gap (t + 1)) := by
            rw [Nat.pow_succ, Nat.mul_assoc]
      _ ≤ k ^ t * ((k - 1) * gap t) :=
          Nat.mul_le_mul_left _ (step t)
      _ = (k - 1) * (k ^ t * gap t) := by ac_rfl
      _ ≤ (k - 1) * ((k - 1) ^ t * gap 0) :=
          Nat.mul_le_mul_left _ ih
      _ = (k - 1) ^ (t + 1) * gap 0 := by
            rw [Nat.pow_succ]
            ac_rfl

#print axioms residual_power_bound
end PortfolioGreedyBounds
