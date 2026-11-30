import Mathlib

namespace MathOS.ExactSequence

def check {m n p : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2)) : Bool :=
  decide (A * D = 0 ∧ D * U + S * A = 1)

theorem exactness {m n p k : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2))
    (h : check A D U S = true)
    (x : Matrix (Fin n) (Fin k) (ZMod 2)) :
    A * x = 0 ↔ ∃ z : Matrix (Fin p) (Fin k) (ZMod 2), D * z = x := by
  unfold check at h
  obtain ⟨hd, hs⟩ := of_decide_eq_true h
  constructor
  · intro hx
    refine ⟨U * x, ?_⟩
    calc
      D * (U * x) = (D * U) * x := (Matrix.mul_assoc D U x).symm
      _ = (D * U) * x + (S * A) * x := by
        rw [Matrix.mul_assoc S A x, hx, Matrix.mul_zero, add_zero]
      _ = (D * U + S * A) * x := (Matrix.add_mul (D * U) (S * A) x).symm
      _ = x := by rw [hs, Matrix.one_mul]
  · rintro ⟨z, hz⟩
    rw [← hz, ← Matrix.mul_assoc, hd, Matrix.zero_mul]

end MathOS.ExactSequence
