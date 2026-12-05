import Mathlib

namespace MathOS.FunctionalAnalysis

/-- A norm bound for every vector, not a sample of vectors. -/
theorem operator_bound {E F : Type*} [NormedAddCommGroup E]
    [NormedAddCommGroup F] [NormedSpace ℝ E] [NormedSpace ℝ F]
    (A : E →L[ℝ] F) (x : E) : ‖A x‖ ≤ ‖A‖ * ‖x‖ :=
  A.le_opNorm x

/-- The residual controls the distance to a fixed point in any metric space. -/
theorem residual_bound {X : Type*} [MetricSpace X] {q : NNReal}
    {T : X → X} (h : ContractingWith q T) (x y : X)
    (hy : Function.IsFixedPt T y) :
    dist x y ≤ dist x (T x) / (1 - (q : ℝ)) :=
  h.dist_le_of_fixedPoint x hy

/-- Existence and uniqueness in a complete nonempty metric space. -/
theorem fixed_point_exists_unique {X : Type*} [MetricSpace X]
    [CompleteSpace X] [Nonempty X] {q : NNReal}
    {T : X → X} (h : ContractingWith q T) :
    ∃! x, Function.IsFixedPt T x := by
  refine ⟨ContractingWith.fixedPoint T h, h.fixedPoint_isFixedPt, ?_⟩
  intro y hy
  exact h.fixedPoint_unique hy

/-- Squared residual estimate used by exact rational certificates. -/
theorem squared_residual {a b q : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hq : q < 1) (h : a ≤ b / (1-q)) :
    a^2 ≤ b^2 / (1-q)^2 := by
  have hp : 0 < 1-q := sub_pos.mpr hq
  have hc : 0 ≤ b / (1-q) := div_nonneg hb hp.le
  calc
    a^2 ≤ (b / (1-q))^2 := by nlinarith [mul_nonneg (sub_nonneg.mpr h) (add_nonneg ha hc)]
    _ = b^2 / (1-q)^2 := by rw [div_pow]

/-- Exact diagonal coordinate equation underlying the infinite fixed point. -/
theorem diagonal_coordinate (d b : ℝ) (h : d ≠ 1) :
    d * (b / (1-d)) + b = b / (1-d) := by
  have hn : 1-d ≠ 0 := sub_ne_zero.mpr (Ne.symm h)
  field_simp [hn] <;> ring

end MathOS.FunctionalAnalysis

#print axioms MathOS.FunctionalAnalysis.operator_bound
#print axioms MathOS.FunctionalAnalysis.residual_bound
#print axioms MathOS.FunctionalAnalysis.fixed_point_exists_unique
#print axioms MathOS.FunctionalAnalysis.squared_residual
#print axioms MathOS.FunctionalAnalysis.diagonal_coordinate
