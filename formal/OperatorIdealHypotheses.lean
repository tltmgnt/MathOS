import Mathlib

/-! Finite spanning and independence contracts for annihilator ideals.
The concrete certificate supplies border equations and coefficient
left-inverse witnesses; their refinement to these hypotheses is separate. -/

namespace MathOS.OperatorIdealHypotheses

variable {K M N I : Type*} [Field K]
  [AddCommGroup M] [Module K M] [AddCommGroup N] [Module K N]

/-- A left inverse proves independence of the image of a coefficient map. -/
theorem injective_of_left_inverse (f : M →ₗ[K] N) (g : N →ₗ[K] M)
    (h : ∀ x, g (f x) = x) : Function.Injective f := by
  intro x y hxy
  calc
    x = g (f x) := (h x).symm
    _ = g (f y) := congrArg g hxy
    _ = y := h y

theorem zero_of_left_inverse (f : M →ₗ[K] N) (g : N →ₗ[K] M)
    (h : ∀ x, g (f x) = x) (x : M) (hx : f x = 0) : x = 0 := by
  have hh := h x
  rw [hx, map_zero] at hh
  exact hh.symm

/-- Coordinate words acting on an initial element. -/
def wordAction (T : I → M →ₗ[K] M) (x : M) : List I → M
  | [] => x
  | i :: is => T i (wordAction T x is)

/-- A stable submodule containing the origin of the action contains
the image of every finite coordinate word, without a word-length cap. -/
theorem word_mem (T : I → M →ₗ[K] M) (S : Submodule K M)
    (x : M) (hx : x ∈ S)
    (stable : ∀ i y, y ∈ S → T i y ∈ S) (w : List I) :
    wordAction T x w ∈ S := by
  induction w with
  | nil => exact hx
  | cons i is ih => exact stable i (wordAction T x is) ih

end MathOS.OperatorIdealHypotheses

#print axioms MathOS.OperatorIdealHypotheses.injective_of_left_inverse
#print axioms MathOS.OperatorIdealHypotheses.zero_of_left_inverse
#print axioms MathOS.OperatorIdealHypotheses.word_mem
