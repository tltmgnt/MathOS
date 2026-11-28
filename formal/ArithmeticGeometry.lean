import Mathlib.AlgebraicGeometry.EllipticCurve.Group
import Mathlib.Tactic

namespace MathOS.ArithmeticGeometry

def shortModel (a b : ℚ) : WeierstrassCurve ℚ :=
  ⟨0, 0, 0, a, b⟩

theorem short_discriminant (a b : ℚ) :
    (shortModel a b).Δ = -16 * (4*a^3 + 27*b^2) := by
  simp only [shortModel, WeierstrassCurve.Δ, WeierstrassCurve.b₂,
    WeierstrassCurve.b₄, WeierstrassCurve.b₆, WeierstrassCurve.b₈]
  ring

theorem short_c4 (a b : ℚ) : (shortModel a b).c₄ = -48*a := by
  simp only [shortModel, WeierstrassCurve.c₄, WeierstrassCurve.b₂,
    WeierstrassCurve.b₄]
  ring

theorem short_c6 (a b : ℚ) : (shortModel a b).c₆ = -864*b := by
  simp only [shortModel, WeierstrassCurve.c₆, WeierstrassCurve.b₂,
    WeierstrassCurve.b₄, WeierstrassCurve.b₆]
  ring

theorem short_equation (a b x y : ℚ) :
    (shortModel a b).toAffine.Equation x y ↔ y^2 = x^3+a*x+b := by
  rw [WeierstrassCurve.Affine.equation_iff]
  simp [shortModel]

/-- The actual Mathlib rational-point group, not just a coordinate test. -/
theorem point_group_assoc (a b : ℚ) (P Q R : (shortModel a b).toAffine.Point) :
    (P+Q)+R = P+(Q+R) := add_assoc P Q R

theorem point_group_inverse (a b : ℚ) (P : (shortModel a b).toAffine.Point) :
    P + (-P) = 0 := add_neg_cancel P

end MathOS.ArithmeticGeometry

#print axioms MathOS.ArithmeticGeometry.short_discriminant
#print axioms MathOS.ArithmeticGeometry.short_c4
#print axioms MathOS.ArithmeticGeometry.short_c6
#print axioms MathOS.ArithmeticGeometry.short_equation
#print axioms MathOS.ArithmeticGeometry.point_group_assoc
#print axioms MathOS.ArithmeticGeometry.point_group_inverse
