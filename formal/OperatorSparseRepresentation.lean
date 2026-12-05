import Mathlib

/-! Termwise rational evaluation and denominator clearing.
These list semantics are mathematical contracts, not a verified decoder
for the Python sparse dictionary or hexadecimal coefficient encoding. -/

namespace MathOS.OperatorSparseRepresentation

structure ClearedTerm where
  coeff : ℚ
  positive : ℕ
  negative : ℕ
  weight : ℚ

def rationalEval : List ClearedTerm → ℚ
  | [] => 0
  | t :: ts => t.coeff * t.weight + rationalEval ts

def positiveEval : List ClearedTerm → ℚ
  | [] => 0
  | t :: ts => (t.positive : ℚ) * t.weight + positiveEval ts

def negativeEval : List ClearedTerm → ℚ
  | [] => 0
  | t :: ts => (t.negative : ℚ) * t.weight + negativeEval ts

theorem eval_append (xs ys : List ClearedTerm) :
    rationalEval (xs ++ ys) = rationalEval xs + rationalEval ys := by
  induction xs with
  | nil => simp [rationalEval]
  | cons t ts ih => simp [rationalEval, ih, add_assoc]

/-- Exact per-coefficient clearing lifts to the entire evaluation. -/
theorem clear_eval (d : ℚ) (ts : List ClearedTerm)
    (h : ∀ t ∈ ts, d * t.coeff = (t.positive : ℚ) - (t.negative : ℚ)) :
    d * rationalEval ts = positiveEval ts - negativeEval ts := by
  induction ts with
  | nil => simp [rationalEval, positiveEval, negativeEval]
  | cons t ts ih =>
      have ht := h t (by simp)
      have htail : ∀ u ∈ ts, d * u.coeff = (u.positive : ℚ) - (u.negative : ℚ) := by
        intro u hu
        exact h u (by simp [hu])
      have hi := ih htail
      simp only [rationalEval, positiveEval, negativeEval, mul_add, ← mul_assoc, ht, hi]
      ring

/-- A positive common scale lets equality of the signed evaluations
establish equality of the original rational evaluations. -/
theorem equal_of_cleared (d : ℚ) (hd : d ≠ 0) (xs ys : List ClearedTerm)
    (hx : ∀ t ∈ xs, d * t.coeff = (t.positive : ℚ) - (t.negative : ℚ))
    (hy : ∀ t ∈ ys, d * t.coeff = (t.positive : ℚ) - (t.negative : ℚ))
    (he : positiveEval xs + negativeEval ys = positiveEval ys + negativeEval xs) :
    rationalEval xs = rationalEval ys := by
  have hx' := clear_eval d xs hx
  have hy' := clear_eval d ys hy
  have hmul : d * rationalEval xs = d * rationalEval ys := by
    linarith
  have hz : d * (rationalEval xs - rationalEval ys) = 0 := by
    rw [mul_sub, hmul, sub_self]
  rcases mul_eq_zero.mp hz with hz | hz
  · exact (hd hz).elim
  · exact sub_eq_zero.mp hz

#print axioms eval_append
#print axioms clear_eval
#print axioms equal_of_cleared

end MathOS.OperatorSparseRepresentation
