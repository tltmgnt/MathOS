import Mathlib

namespace MathOS.ResearchAcceleration

/-- Induction establishes a supplied invariant for every natural step. -/
theorem invariant_all (P : ℕ → Prop) (base : P 0)
    (step : ∀ n, P n → P (n+1)) : ∀ n, P n := by
  intro n
  induction n with
  | zero => exact base
  | succ n ih => exact step n ih

/-- Conditional Cauchy transfer through a vanishing approximation error.
The hypotheses must be proved independently for the actual solution family. -/
theorem cauchy_transfer {α : Type*} [PseudoMetricSpace α] (x y : ℕ → α)
    (hx : ∀ ε : ℝ, 0 < ε → ∃ N : ℕ, ∀ n ≥ N, dist (x n) (y n) < ε)
    (hy : ∀ ε : ℝ, 0 < ε → ∃ N : ℕ, ∀ n ≥ N, ∀ m ≥ N, dist (y n) (y m) < ε) :
    ∀ ε : ℝ, 0 < ε → ∃ N : ℕ, ∀ n ≥ N, ∀ m ≥ N, dist (x n) (x m) < ε := by
  intro ε he
  have hthird : 0 < ε / 3 := by linarith
  obtain ⟨A, hA⟩ := hx (ε / 3) hthird
  obtain ⟨B, hB⟩ := hy (ε / 3) hthird
  refine ⟨max A B, ?_⟩
  intro n hn m hm
  have h1 := hA n (le_trans (le_max_left A B) hn)
  have h2 := hB n (le_trans (le_max_right A B) hn)
    m (le_trans (le_max_right A B) hm)
  have h3 := hA m (le_trans (le_max_left A B) hm)
  have ht1 := dist_triangle (x n) (y n) (x m)
  have ht2 := dist_triangle (y n) (y m) (x m)
  rw [dist_comm (y m) (x m)] at ht2
  linarith

end MathOS.ResearchAcceleration

#print axioms MathOS.ResearchAcceleration.invariant_all
#print axioms MathOS.ResearchAcceleration.cauchy_transfer
