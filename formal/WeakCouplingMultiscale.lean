import Mathlib

namespace MathOS.WeakCouplingMultiscale

theorem casimir_first_order (j : ℚ) :
    2*(j*(j+2)/4) = j*(j+2)/2 := by ring

theorem gamma_weight_loss (u w : ℝ) (hw : 0≤w)
    (h : w^2=1-u) (h' : w≤1) : 1-w≤u := by
  nlinarith [mul_nonneg hw (sub_nonneg.mpr h')]

theorem cap_defect_bound (d r : ℝ) (hd : 0≤d) (hr : 0≤r)
    (h : r≤4*d) : r^2/2≤8*d^2 := by
  nlinarith [mul_nonneg (sub_nonneg.mpr h) (show 0≤4*d+r by linarith)]

theorem inverse_drift (b c k x : ℝ) (hc : 0≤c) (hx : 0≤x) :
    b-k*x^2≤b+c*x-k*x^2 := by
  linarith [mul_nonneg hc hx]

theorem positive_reciprocal_order (a b : ℝ) (ha : 0<a) (h : a≤b) :
    1/b≤1/a := by
  have hb : 0<b := lt_of_lt_of_le ha h
  exact (div_le_div_iff₀ hb ha).2 (by linarith)

theorem telescoping_product (a b c d : ℝ) :
    a*b-c*d=(a-c)*b+c*(b-d) := by ring

end MathOS.WeakCouplingMultiscale

#print axioms MathOS.WeakCouplingMultiscale.casimir_first_order
#print axioms MathOS.WeakCouplingMultiscale.gamma_weight_loss
#print axioms MathOS.WeakCouplingMultiscale.cap_defect_bound
#print axioms MathOS.WeakCouplingMultiscale.inverse_drift
#print axioms MathOS.WeakCouplingMultiscale.positive_reciprocal_order
#print axioms MathOS.WeakCouplingMultiscale.telescoping_product
