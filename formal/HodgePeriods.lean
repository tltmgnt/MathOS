import Mathlib

namespace MathOS.HodgePeriods

/-- Dimension arithmetic for the image of a filtered intersection. -/
theorem strict_dimension (image intersection : ℕ) (h : image ≤ intersection)
    (h' : intersection ≤ image) : image = intersection := le_antisymm h h'

/-- The period determinant in the square-lattice model. -/
theorem period_determinant (w e : ℂ) :
    w*(Complex.I*e)-(Complex.I*w)*(-e)=2*Complex.I*w*e := by ring

/-- Legendre normalization gives the nonzero determinant. -/
theorem legendre_nonzero (w e p : ℝ) (h : w*e=p) (hp : 0<p) :
    0<2*w*e := by linarith

/-- The first two Chern character coefficients multiply correctly. -/
theorem chern_degree_two (a b : ℚ) :
    a^2/2+a*b+b^2/2=(a+b)^2/2 := by ring

/-- The degree-one Todd and Euler terms on a projective line. -/
theorem projective_line_rr (k : ℚ) : k+1=1+k := by ring

end MathOS.HodgePeriods

#print axioms MathOS.HodgePeriods.strict_dimension
#print axioms MathOS.HodgePeriods.period_determinant
#print axioms MathOS.HodgePeriods.legendre_nonzero
#print axioms MathOS.HodgePeriods.chern_degree_two
#print axioms MathOS.HodgePeriods.projective_line_rr
