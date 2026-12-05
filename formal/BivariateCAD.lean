import Mathlib

namespace MathOS.BivariateCAD

/-- A division identity specializes wherever the denominator is nonzero. -/
theorem specialization (a b q : ℝ) (hb : b ≠ 0) (h : a=b*q) :
    a/b=q := by
  apply (div_eq_iff hb).2
  simpa [mul_comm] using h

/-- Clearing a nonvanishing denominator preserves the zero set. -/
theorem clear_denominator (a b : ℝ) (hb : b ≠ 0) :
    a/b=0 ↔ a=0 := by
  constructor
  · intro h
    have h' := (div_eq_iff hb).1 h
    simpa using h'
  · intro h
    simp [h]

/-- An interval enclosure with strictly positive lower endpoint certifies sign. -/
theorem interval_sign (l x r : ℝ) (hl : 0 < l) (h : l ≤ x ∧ x ≤ r) :
    0 < x := hl.trans_le h.1

/-- A product of nonvanishing factors is nonvanishing. -/
theorem nonvanishing_product (a b : ℝ) (ha : a ≠ 0) (hb : b ≠ 0) :
    a*b ≠ 0 := mul_ne_zero ha hb

/-- Universal-existential reasoning from a covering family of base cells.
    The fiber existence premise must hold for every point of the base cell. -/
theorem forall_exists_cells {ι α β : Type*}
    (cell : ι → α → Prop) (P : α → β → Prop)
    (cover : ∀ x, ∃ i, cell i x)
    (fiber : ∀ i x, cell i x → ∃ y, P x y) :
    ∀ x, ∃ y, P x y := by
  intro x
  obtain ⟨i, hi⟩ := cover x
  exact fiber i x hi

/-- A base witness with a universal fiber proves the opposite alternation. -/
theorem exists_forall_cell {α β : Type*} (P : α → β → Prop)
    (x : α) (h : ∀ y, P x y) : ∃ z, ∀ y, P z y :=
  ⟨x,h⟩

end MathOS.BivariateCAD

#print axioms MathOS.BivariateCAD.specialization
#print axioms MathOS.BivariateCAD.clear_denominator
#print axioms MathOS.BivariateCAD.interval_sign
#print axioms MathOS.BivariateCAD.nonvanishing_product
#print axioms MathOS.BivariateCAD.forall_exists_cells
#print axioms MathOS.BivariateCAD.exists_forall_cell
