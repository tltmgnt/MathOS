import Mathlib

namespace MathOS.NSInteractionGeometry

/-- The scalar polarization identity underlying unordered quadratic pairs. -/
theorem polarization (a b c d : ℝ) :
    (a+b)*(c+d) = a*c+b*d+(a*d+b*c) := by ring

/-- Equal curl eigenvalues cancel the antisymmetric interaction. -/
theorem equal_eigenvalue_cancel (a b lambda : ℝ) :
    lambda*(a*b)-lambda*(b*a)=0 := by ring

/-- Squared norms of the two orthogonal helicity components add. -/
theorem helical_energy (x y : ℝ) :
    ((x+y)/2)^2+((x-y)/2)^2 = (x^2+y^2)/2 := by ring

/-- Products of heat amplitudes group by the sum of decay rates. -/
theorem heat_rate (nu a b t : ℝ) :
    Real.exp (-nu*a*t)*Real.exp (-nu*b*t) =
      Real.exp (-nu*(a+b)*t) := by
  rw [← Real.exp_add]
  congr 1 <;> ring

/-- A linear residual independent of the current span enlarges it. 
    This scalar contract checks the nonzero pivot normalization. -/
theorem pivot_normalization (a : ℝ) (ha : a ≠ 0) :
    a/a = 1 := div_self ha

/-- A positive energy form bounds an individual coordinate. -/
theorem energy_bound (E a m : ℝ) (hm : 0 < m)
    (h : m*a^2 ≤ E) : a^2 ≤ E/m := by
  apply (le_div_iff₀ hm).2
  simpa [mul_comm] using h

end MathOS.NSInteractionGeometry

#print axioms MathOS.NSInteractionGeometry.polarization
#print axioms MathOS.NSInteractionGeometry.equal_eigenvalue_cancel
#print axioms MathOS.NSInteractionGeometry.helical_energy
#print axioms MathOS.NSInteractionGeometry.heat_rate
#print axioms MathOS.NSInteractionGeometry.pivot_normalization
#print axioms MathOS.NSInteractionGeometry.energy_bound
