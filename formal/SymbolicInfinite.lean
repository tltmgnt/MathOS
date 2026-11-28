import Mathlib

namespace MathOS.SymbolicInfinite

/-- A recurrence with a fixed initial value determines the entire sequence. -/
theorem recurrence_unique {A : Type*} (s : ℕ → A → A)
    (f g : ℕ → A) (h0 : f 0 = g 0)
    (hf : ∀ n, f (n+1) = s n (f n))
    (hg : ∀ n, g (n+1) = s n (g n)) :
    ∀ n, f n = g n := by
  intro n
  induction n with
  | zero => exact h0
  | succ n ih =>
    change f (n+1) = g (n+1)
    rw [hf, hg, ih]

/-- Exact telescoping is an induction principle for every natural index. -/
theorem scaled_telescoping (p q : ℕ → ℕ) (k : ℕ)
    (h0 : q 0 = 0) (hs : ∀ n, q (n+1) = q n + k * p n) :
    ∀ n, k * Finset.sum (Finset.range n) p = q n := by
  intro n
  induction n with
  | zero => simp [h0]
  | succ n ih =>
    change k * Finset.sum (Finset.range (n+1)) p = q (n+1)
    rw [Finset.sum_range_succ, Nat.mul_add, ih, hs]

/-- An additive map on Nat is determined by its value at one. -/
theorem additive_map_generator (f : ℕ → ℕ) (h0 : f 0 = 0)
    (ha : ∀ x y, f (x+y) = f x + f y) :
    ∀ n, f n = n * f 1 := by
  intro n
  induction n with
  | zero => simp [h0]
  | succ n ih =>
    change f (n+1) = (n+1) * f 1
    rw [ha, ih, Nat.add_mul, Nat.one_mul]

end MathOS.SymbolicInfinite

#print axioms MathOS.SymbolicInfinite.recurrence_unique
#print axioms MathOS.SymbolicInfinite.scaled_telescoping
#print axioms MathOS.SymbolicInfinite.additive_map_generator
