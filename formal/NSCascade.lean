import Mathlib

namespace MathOS.NSCascade

/-- Opposite directed transfers cancel in the total energy budget. -/
theorem exchange_cancel (x y : ℝ) (h : x = -y) : x+y=0 := by
  linarith

/-- Telescoping a trilinear product isolates one error per factor. -/
theorem triple_difference (a b c x y z : ℝ) :
    a*b*c-x*y*z = (a-x)*b*c+x*(b-y)*c+x*y*(c-z) := by ring

/-- Young absorption of the low-high interaction, with the explicit constant. -/
theorem cross_absorption (L x y δ : ℝ) (hd : 0 < δ) :
    6*L*x*y ≤ δ*x^2/2+18*L^2*y^2/δ := by
  have h : 6*L*x*y ≤ (δ^2*x^2+36*L^2*y^2)/(2*δ) := by
    apply (le_div_iff₀ (show 0 < 2*δ by positivity)).2
    nlinarith [sq_nonneg (δ*x-6*L*y)]
  calc
    6*L*x*y ≤ (δ^2*x^2+36*L^2*y^2)/(2*δ) := h
    _ = δ*x^2/2+18*L^2*y^2/δ := by
      field_simp [ne_of_gt hd] <;> ring

/-- Frequency damping converts the high dissipation into a critical tail term. -/
theorem tail_comparison (d a b F C δ w : ℝ)
    (hd : 0 ≤ δ) (hw : w*a ≤ b)
    (h : d+δ*b/2 ≤ F+C*a) :
    d ≤ F-(δ*w/2-C)*a := by
  have hm := mul_le_mul_of_nonneg_left hw hd
  nlinarith

/-- Inward comparison at the proposed barrier. -/
theorem boundary (F γ η : ℝ) (h : F ≤ γ*η) : F-γ*η ≤ 0 := by
  linarith

end MathOS.NSCascade

#print axioms MathOS.NSCascade.exchange_cancel
#print axioms MathOS.NSCascade.triple_difference
#print axioms MathOS.NSCascade.cross_absorption
#print axioms MathOS.NSCascade.tail_comparison
#print axioms MathOS.NSCascade.boundary
