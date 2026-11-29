import Mathlib

open scoped BigOperators

namespace MathOS.NSSemialgebraic

/-- A product of two nonnegative constraint values is nonnegative. -/
theorem product_nonneg (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ a*b := mul_nonneg ha hb

/-- An ideal term vanishes on the equality set. -/
theorem ideal_vanishes (q h : ℝ) (hh : h=0) : q*h=0 := by
  rw [hh,mul_zero]

/-- Finite sums of nonnegative preordering terms stay nonnegative. -/
theorem preordering_nonneg {ι : Type*} (s : Finset ι) (a : ι → ℝ)
    (h : ∀ i ∈ s, 0 ≤ a i) : 0 ≤ ∑ i ∈ s, a i :=
  Finset.sum_nonneg h

/-- A representation of minus one by nonnegative terms is contradictory. -/
theorem infeasible (a : ℝ) (ha : 0 ≤ a) (h : -1=a) : False := by
  linarith

/-- A certified lower bound and matching feasible value prove optimality. -/
theorem optimality (f L U : ℝ) (hl : L ≤ f) (hu : U=L) : U ≤ f := by
  linarith

/-- The scalar integrated budget used after region invariance. -/
theorem dissipation_budget (V0 V1 c D : ℝ)
    (hc : 0 < c) (hv : 0 ≤ V1) (h : V1+c*D ≤ V0) :
    D ≤ V0/c := by
  apply (le_div_iff₀ hc).2
  linarith [show D*c=c*D by ring]

end MathOS.NSSemialgebraic

#print axioms MathOS.NSSemialgebraic.product_nonneg
#print axioms MathOS.NSSemialgebraic.ideal_vanishes
#print axioms MathOS.NSSemialgebraic.preordering_nonneg
#print axioms MathOS.NSSemialgebraic.infeasible
#print axioms MathOS.NSSemialgebraic.optimality
#print axioms MathOS.NSSemialgebraic.dissipation_budget
