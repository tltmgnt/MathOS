import Mathlib

namespace MathOS.ChainSplit

def check {m n p : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (E F G : Matrix (Fin n) (Fin n) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2)) : Bool :=
  decide (A * D = 0 ∧ E + F + G = 1 ∧ E = D * U ∧ G = S * A ∧
    E * D = D ∧ F * D = 0 ∧ A * E = 0 ∧ A * F = 0)

theorem sound {m n p : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (E F G : Matrix (Fin n) (Fin n) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2))
    (h : check A D E F G U S = true) :
    A * D = 0 ∧ E + F + G = 1 ∧ E = D * U ∧ G = S * A ∧
    E * D = D ∧ F * D = 0 ∧ A * E = 0 ∧ A * F = 0 := by
  unfold check at h
  exact of_decide_eq_true h

theorem cycle_split {m n p k : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (E F G : Matrix (Fin n) (Fin n) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2))
    (h : check A D E F G U S = true)
    (x : Matrix (Fin n) (Fin k) (ZMod 2))
    (hx : A * x = 0) :
    x = D * (U * x) + F * x ∧ A * (F * x) = 0 := by
  obtain ⟨_, hs, he, hg, _, _, _, hf⟩ := sound A D E F G U S h
  have hz : G * x = 0 := by
    rw [hg, Matrix.mul_assoc, hx, Matrix.mul_zero]
  constructor
  · calc
      x = (1 : Matrix (Fin n) (Fin n) (ZMod 2)) * x := by simp
      _ = (E + F + G) * x := by rw [hs]
      _ = E * x + F * x := by rw [Matrix.add_mul, Matrix.add_mul, hz, add_zero]
      _ = D * (U * x) + F * x := by rw [he, Matrix.mul_assoc]
  · rw [← Matrix.mul_assoc, hf, Matrix.zero_mul]

theorem boundary_invariance {m n p k : Nat}
    (A : Matrix (Fin m) (Fin n) (ZMod 2))
    (D : Matrix (Fin n) (Fin p) (ZMod 2))
    (E F G : Matrix (Fin n) (Fin n) (ZMod 2))
    (U : Matrix (Fin p) (Fin n) (ZMod 2))
    (S : Matrix (Fin n) (Fin m) (ZMod 2))
    (h : check A D E F G U S = true)
    (x : Matrix (Fin n) (Fin k) (ZMod 2))
    (z : Matrix (Fin p) (Fin k) (ZMod 2)) :
    F * (x + D * z) = F * x := by
  obtain ⟨_, _, _, _, _, hf, _, _⟩ := sound A D E F G U S h
  rw [Matrix.mul_add, ← Matrix.mul_assoc, hf, Matrix.zero_mul, add_zero]

end MathOS.ChainSplit
