import Mathlib

namespace MathOS.RealAlgebraicQE

/-- Positive rescaling preserves the sign of a Sturm-chain term. -/
theorem positive_rescale (a x : ℝ) (ha : 0 < a) :
    (0 < a*x ↔ 0 < x) := by
  constructor
  · intro h
    by_contra! hx
    exact (not_lt_of_ge (mul_nonpos_of_nonneg_of_nonpos (le_of_lt ha) hx)) h
  · intro h
    exact mul_pos ha h

/-- The negative-remainder identity gives opposite neighbor values
    when the middle term vanishes. -/
theorem sturm_neighbor (a b c q : ℝ) (h : a=q*b-c) (hb : b=0) :
    a = -c := by
  rw [hb] at h
  linarith

/-- A nonzero factor in a polynomial product cannot create a root. -/
theorem factor_root (a b : ℝ) (hb : b ≠ 0) :
    a*b=0 ↔ a=0 := by
  constructor
  · intro h
    exact (mul_eq_zero.mp h).resolve_right hb
  · intro h
    rw [h,zero_mul]

/-- Adjacent disjoint isolating intervals order their enclosed points. -/
theorem root_order (a b c d x y : ℝ)
    (hx : a < x ∧ x < b) (hy : c < y ∧ y < d)
    (h : b ≤ c) : x < y := by
  linarith [hx.2,hy.1]

/-- Partition coverage transfers a finite-cell universal proof. -/
theorem universal_cells {ι α : Type*} (cell : ι → α → Prop) (P : α → Prop)
    (cover : ∀ x, ∃ i, cell i x)
    (localProof : ∀ i x, cell i x → P x) : ∀ x, P x := by
  intro x
  obtain ⟨i, hi⟩ := cover x
  exact localProof i x hi

/-- A witnessed failing cell refutes universal truth. -/
theorem counterexample {α : Type*} (P : α → Prop) (x : α) (h : ¬ P x) :
    ¬ ∀ y, P y := by
  intro hall
  exact h (hall x)

end MathOS.RealAlgebraicQE

#print axioms MathOS.RealAlgebraicQE.positive_rescale
#print axioms MathOS.RealAlgebraicQE.sturm_neighbor
#print axioms MathOS.RealAlgebraicQE.factor_root
#print axioms MathOS.RealAlgebraicQE.root_order
#print axioms MathOS.RealAlgebraicQE.universal_cells
#print axioms MathOS.RealAlgebraicQE.counterexample
