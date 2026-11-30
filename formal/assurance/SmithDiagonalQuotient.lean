import Mathlib

/- Candidate diagonal quotient semantics, not yet replayed in Lean.
   Concatenate after the exact original SmithBasis.lean for the checker
   countermodels below, removing this import in the concatenated copy. -/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance.Smith

def normal {n : Nat} (d x : Fin n → Int) : Fin n → Int :=
  fun i => x i % d i

-- Int remainder modulo zero is the integer itself, so zero diagonal
-- entries are free coordinates, not finite residues.
theorem free_coordinate {n : Nat} (d x : Fin n → Int)
    (i : Fin n) (h : d i = 0) : normal d x i = x i := by
  simp [normal, h]

theorem diagonal_fiber {n : Nat} (d x y : Fin n → Int) :
    normal d x = normal d y ↔ ∃ z : Fin n → Int,
      ∀ i, y i - x i = d i * z i := by
  classical
  constructor
  · intro h
    have hd : ∀ i, d i ∣ y i - x i := by
      intro i
      have hi : Int.ModEq (d i) (x i) (y i) := congrFun h i
      exact Int.modEq_iff_dvd.mp hi
    choose z hz using hd
    exact ⟨z, hz⟩
  · rintro ⟨z, hz⟩
    funext i
    have hi : Int.ModEq (d i) (x i) (y i) :=
      Int.modEq_iff_dvd.mpr ⟨z i, hz i⟩
    exact hi

-- The exact original checker accepts diagonal data without the Smith
-- divisibility-chain condition. This is a scope counterexample only.
theorem core_accepts_nondivisible :
    MathOS.SmithBasis.check
      (!![2, 0; 0, 3] : Matrix (Fin 2) (Fin 2) Int)
      (!![2, 0; 0, 3] : Matrix (Fin 2) (Fin 2) Int)
      1 1 1 1 = true ∧ ¬ ((2 : Int) ∣ 3) := by
  decide

theorem core_accepts_nondiagonal :
    MathOS.SmithBasis.check
      (!![1, 1; 0, 1] : Matrix (Fin 2) (Fin 2) Int)
      (!![1, 1; 0, 1] : Matrix (Fin 2) (Fin 2) Int)
      1 1 1 1 = true := by
  decide

end MathOS.Assurance.Smith

#print axioms MathOS.SmithBasis.sound
#print axioms MathOS.SmithBasis.transport
#print axioms MathOS.SmithBasis.kernel_transport
#print axioms MathOS.Assurance.Smith.free_coordinate
#print axioms MathOS.Assurance.Smith.diagonal_fiber
#print axioms MathOS.Assurance.Smith.core_accepts_nondivisible
#print axioms MathOS.Assurance.Smith.core_accepts_nondiagonal
