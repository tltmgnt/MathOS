import Mathlib

namespace MathOS.ConstructiveRealStrategies

/-- A section with a verified isolating property provides a root witness. -/
theorem section_witness (f : ℝ → ℝ) (a b x : ℝ)
    (hx : a < x ∧ x < b) (h : f x = 0) :
    ∃ y, a < y ∧ y < b ∧ f y = 0 :=
  ⟨x, hx.1, hx.2, h⟩

/-- Midpoints lie strictly within a nonempty bounded sector. -/
theorem sector_midpoint (a b : ℝ) (h : a < b) :
    a < (a+b)/2 ∧ (a+b)/2 < b := by
  constructor <;> linarith

/-- A rational point below a root's lower bound lies in its left sector. -/
theorem left_sector (a x : ℝ) (h : a < x) : a-1 < x := by
  linarith

/-- The analogous right sector choice. -/
theorem right_sector (b x : ℝ) (h : x < b) : x < b+1 := by
  linarith

/-- A dependent witness rule, valid at every preceding move,
    certifies a universal-existential proposition. -/
theorem dependent_choice {α β : Type*} (P : α → β → Prop)
    (w : α → β) (h : ∀ x, P x (w x)) : ∀ x, ∃ y, P x y :=
  fun x => ⟨w x,h x⟩

/-- A dependent counterchoice refutes existential-universal truth. -/
theorem dependent_counterchoice {α β : Type*} (P : α → β → Prop)
    (w : α → β) (h : ∀ x, ¬ P x (w x)) : ¬ ∃ x, ∀ y, P x y := by
  rintro ⟨x,hx⟩
  exact h x (hx (w x))

end MathOS.ConstructiveRealStrategies

#print axioms MathOS.ConstructiveRealStrategies.section_witness
#print axioms MathOS.ConstructiveRealStrategies.sector_midpoint
#print axioms MathOS.ConstructiveRealStrategies.left_sector
#print axioms MathOS.ConstructiveRealStrategies.right_sector
#print axioms MathOS.ConstructiveRealStrategies.dependent_choice
#print axioms MathOS.ConstructiveRealStrategies.dependent_counterchoice
