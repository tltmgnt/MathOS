import Mathlib

namespace MathOS.DescentLFunctions

theorem split_cubic (x a b c : ℚ) (h : a+b+c=0) :
    (x-a)*(x-b)*(x-c)=x^3+(a*b+a*c+b*c)*x-a*b*c := by
  have hc : c = -a-b := by linarith
  rw [hc]
  ring

theorem congruent_five_point :
    (75/8:ℚ)^2=(25/4)^3-25*(25/4) := by norm_num

theorem squareclass_product (a b c u v w z : ℚ)
    (h : a*b*c=z^2) :
    (a*u^2)*(b*v^2)*(c*w^2)=(z*u*v*w)^2 := by
  calc
    (a*u^2)*(b*v^2)*(c*w^2)=(a*b*c)*(u*v*w)^2 := by ring
    _=(z*u*v*w)^2 := by rw [h]; ring

theorem homogeneous_difference (a b x y u v : ℚ)
    (h : a*u^2+x*v^2=b*y^2) :
    a*u^2-b*y^2 = -x*v^2 := by linarith

theorem geometric_denominator (r : ℝ) (hr : r<1) :
    0<1-r := sub_pos.mpr hr

theorem nonvanishing (x a : ℝ) (ha : 0<a) (hx : a≤x) :
    x≠0 := ne_of_gt (lt_of_lt_of_le ha hx)

theorem odd_sign_vanishing (x : ℂ) (h : x = -x) : x=0 := by
  linear_combination (1/2:ℂ) * h

end MathOS.DescentLFunctions

#print axioms MathOS.DescentLFunctions.split_cubic
#print axioms MathOS.DescentLFunctions.congruent_five_point
#print axioms MathOS.DescentLFunctions.squareclass_product
#print axioms MathOS.DescentLFunctions.homogeneous_difference
#print axioms MathOS.DescentLFunctions.geometric_denominator
#print axioms MathOS.DescentLFunctions.nonvanishing
#print axioms MathOS.DescentLFunctions.odd_sign_vanishing
