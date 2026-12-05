import Mathlib

/-! An executable certificate for a split matrix factorization.
The theorem proves its algebraic identities for arbitrary finite dimensions.
No claim about the correctness of the Python pivot search is assumed. -/
namespace MathOS.RankCertificate

def check {m n r : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (C : Matrix (Fin r) (Fin n) (ZMod 2))
    (L : Matrix (Fin r) (Fin m) (ZMod 2))
    (R : Matrix (Fin n) (Fin r) (ZMod 2)) : Bool :=
  decide (A = B * C ∧ L * B = 1 ∧ C * R = 1)

theorem sound {m n r : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (C : Matrix (Fin r) (Fin n) (ZMod 2))
    (L : Matrix (Fin r) (Fin m) (ZMod 2))
    (R : Matrix (Fin n) (Fin r) (ZMod 2))
    (h : check A B C L R = true) :
    A = B * C ∧ L * B = 1 ∧ C * R = 1 := by
  unfold check at h
  exact of_decide_eq_true h

theorem recover {m n r : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (B : Matrix (Fin m) (Fin r) (ZMod 2))
    (C : Matrix (Fin r) (Fin n) (ZMod 2))
    (L : Matrix (Fin r) (Fin m) (ZMod 2))
    (R : Matrix (Fin n) (Fin r) (ZMod 2))
    (h : check A B C L R = true) :
    L * A = C ∧ A * R = B := by
  obtain ⟨ha, hl, hr⟩ := sound A B C L R h
  constructor
  · calc
      L * A = L * (B * C) := by rw [ha]
      _ = (L * B) * C := (Matrix.mul_assoc L B C).symm
      _ = C := by rw [hl]; simp
  · calc
      A * R = (B * C) * R := by rw [ha]
      _ = B * (C * R) := Matrix.mul_assoc B C R
      _ = B := by rw [hr]; simp

end MathOS.RankCertificate
