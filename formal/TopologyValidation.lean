import Mathlib

namespace MathOS.TopologyValidation

/-- An occurrence of a generator in a relation determines the generator
    as a word in the other generators. The word-level replay uses this
    identity (or the inverse occurrence variant) for Tietze elimination. -/
theorem solve_positive {G : Type*} [Group G] (a g b : G)
    (h : a*g*b = 1) : g = (b*a)⁻¹ := by
  calc
    g = a⁻¹*(a*g*b)*b⁻¹ := by group
    _ = (b*a)⁻¹ := by rw [h]; group

theorem solve_negative {G : Type*} [Group G] (a g b : G)
    (h : a*g⁻¹*b = 1) : g = b*a := by
  have he := solve_positive a g⁻¹ b h
  calc
    g = (g⁻¹)⁻¹ := by simp
    _ = b*a := by rw [he]; simp

/-- A nonidentity image rules out an identity element. Applied to a
    presentation homomorphism, this is a nontriviality witness. -/
theorem nontrivial_image {G H : Type*} [Group G] [Group H]
    (f : G →* H) (g : G) (h : f g ≠ 1) : g ≠ 1 := by
  intro hg
  apply h
  rw [hg, map_one]

/-- Alternating face terms cancel in pairs in the local boundary-square
    identity. This is algebraic, not a formal triangulation theorem. -/
theorem alternating_cancellation {A : Type*} [AddCommGroup A]
    (a b c : A) : (a-b)+(c-a)+(b-c) = 0 := by abel

end MathOS.TopologyValidation

#print axioms MathOS.TopologyValidation.solve_positive
#print axioms MathOS.TopologyValidation.solve_negative
#print axioms MathOS.TopologyValidation.nontrivial_image
#print axioms MathOS.TopologyValidation.alternating_cancellation
