import Mathlib

namespace MathOS.SmithBasis

def check {m n : Nat}
    (A S : Matrix (Fin m) (Fin n) Int)
    (U Ui : Matrix (Fin m) (Fin m) Int)
    (V Vi : Matrix (Fin n) (Fin n) Int) : Bool :=
  decide ((U * A) * V = S ∧ U * Ui = 1 ∧ Ui * U = 1 ∧
    V * Vi = 1 ∧ Vi * V = 1)

theorem sound {m n : Nat}
    (A S : Matrix (Fin m) (Fin n) Int)
    (U Ui : Matrix (Fin m) (Fin m) Int)
    (V Vi : Matrix (Fin n) (Fin n) Int)
    (h : check A S U Ui V Vi = true) :
    (U * A) * V = S ∧ U * Ui = 1 ∧ Ui * U = 1 ∧
      V * Vi = 1 ∧ Vi * V = 1 := by
  unfold check at h
  exact of_decide_eq_true h

theorem transport {m n k : Nat}
    (A S : Matrix (Fin m) (Fin n) Int)
    (U Ui : Matrix (Fin m) (Fin m) Int)
    (V Vi : Matrix (Fin n) (Fin n) Int)
    (h : check A S U Ui V Vi = true)
    (x : Matrix (Fin n) (Fin k) Int) :
    U * (A * x) = S * (Vi * x) := by
  obtain ⟨hs, _, _, hv, _⟩ := sound A S U Ui V Vi h
  calc
    U * (A * x) = (U * A) * x := (Matrix.mul_assoc U A x).symm
    _ = (U * A) * (V * (Vi * x)) := by
      rw [← Matrix.mul_assoc V Vi x, hv, Matrix.one_mul]
    _ = ((U * A) * V) * (Vi * x) := (Matrix.mul_assoc (U * A) V (Vi * x)).symm
    _ = S * (Vi * x) := by rw [hs]

theorem kernel_transport {m n k : Nat}
    (A S : Matrix (Fin m) (Fin n) Int)
    (U Ui : Matrix (Fin m) (Fin m) Int)
    (V Vi : Matrix (Fin n) (Fin n) Int)
    (h : check A S U Ui V Vi = true)
    (x : Matrix (Fin n) (Fin k) Int) :
    A * x = 0 ↔ S * (Vi * x) = 0 := by
  have ht := transport A S U Ui V Vi h x
  obtain ⟨_, _, hu, _, _⟩ := sound A S U Ui V Vi h
  constructor
  · intro hx
    rw [← ht, hx, Matrix.mul_zero]
  · intro hx
    have hz : U * (A * x) = 0 := ht.trans hx
    calc
      A * x = (Ui * U) * (A * x) := by rw [hu, Matrix.one_mul]
      _ = Ui * (U * (A * x)) := Matrix.mul_assoc Ui U (A * x)
      _ = 0 := by rw [hz, Matrix.mul_zero]

end MathOS.SmithBasis
