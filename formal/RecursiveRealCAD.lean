import Mathlib

namespace MathOS.RecursiveRealCAD

/-- If two factors have no zero, their product has no zero. -/
theorem nonzero_product (a b : ℝ) (ha : a ≠ 0) (hb : b ≠ 0) :
    a*b ≠ 0 := mul_ne_zero ha hb

/-- A two-by-two characteristic determinant detects rank loss
    when the first diagonal entry does not vanish. -/
theorem two_by_two_rank_identity (a b c : ℝ) (ha : a ≠ 0)
    (h : a*c-b^2=0) : c=b^2/a := by
  apply (eq_div_iff ha).2
  linarith [show c*a=a*c by ring]

/-- Positive rational interval refinement preserves strict ordering. -/
theorem ordered_refinement (l m r x : ℝ)
    (h : l < m ∧ m < r) (hx : l < x ∧ x < m) :
    l < x ∧ x < r :=
  ⟨hx.1,hx.2.trans h.2⟩

/-- A covering family of cells suffices for universal evaluation. -/
theorem forall_cover {ι α : Type*} (C : ι → α → Prop) (P : α → Prop)
    (cover : ∀ x, ∃ i, C i x) (h : ∀ i x, C i x → P x) :
    ∀ x, P x := by
  intro x
  obtain ⟨i, hi⟩ := cover x
  exact h i x hi

/-- Existence on a cell transfers to the whole quantified domain. -/
theorem exists_cell {ι α : Type*} (C : ι → α → Prop) (P : α → Prop)
    (h : ∃ i x, C i x ∧ P x) : ∃ x, P x := by
  obtain ⟨i,x,_,hp⟩ := h
  exact ⟨x,hp⟩

/-- A nonempty sign-invariant cell can be represented by one sample. -/
theorem sample_equivalence {α : Type*} (C P : α → Prop)
    (s : α) (hs : C s) (inv : ∀ x y, C x → C y → (P x ↔ P y)) :
    (∀ x, C x → P x) ↔ P s := by
  constructor
  · intro h
    exact h s hs
  · intro h x hx
    exact (inv s x hs hx).mp h

end MathOS.RecursiveRealCAD

#print axioms MathOS.RecursiveRealCAD.nonzero_product
#print axioms MathOS.RecursiveRealCAD.two_by_two_rank_identity
#print axioms MathOS.RecursiveRealCAD.ordered_refinement
#print axioms MathOS.RecursiveRealCAD.forall_cover
#print axioms MathOS.RecursiveRealCAD.exists_cell
#print axioms MathOS.RecursiveRealCAD.sample_equivalence
