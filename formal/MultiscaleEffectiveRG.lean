import Mathlib

namespace MathOS.MultiscaleEffectiveRG

theorem schur_margin (a d b m : ℝ) (hm : 0 < m)
    (hd : m ≤ d) (ha : m ≤ a)
    (h : b^2 ≤ (a-m)*(d-m)) : m ≤ a-b^2/d := by
  have hd' : 0 < d := lt_of_lt_of_le hm hd
  have ha' : 0 ≤ a-m := sub_nonneg.mpr ha
  have hh : b^2 ≤ (a-m)*d := by
    calc
      b^2 ≤ (a-m)*(d-m) := h
      _ ≤ (a-m)*d := mul_le_mul_of_nonneg_left (by linarith) ha'
  have hv := (div_le_iff₀ hd').2 hh
  linarith

theorem shell_curvature_positive (a s r : ℝ) (ha : 0 < a)
    (hs : 0 ≤ s) (hr : 0 < r) : 0 < r^2*a/(1+a*s) := by
  apply div_pos
  · exact mul_pos (pow_pos hr 2) ha
  · have h := mul_nonneg ha.le hs
    linarith

theorem shell_composition (s t u r q : ℝ) :
    (s+r^2*t)+(r*q)^2*u = s+r^2*(t+q^2*u) := by ring

theorem cumulant_six_bound (m2 m4 m6 m3sq : ℝ)
    (h6 : |m6| ≤ 96)
    (h3 : |m3sq| ≤ 16)
    (h42 : |m4*m2| ≤ 16) (h23 : |m2^3| ≤ 1) :
    |m6-15*m4*m2-10*m3sq+30*m2^3| ≤ 526 := by
  apply abs_le.mpr
  have a := abs_le.mp h6
  have b := abs_le.mp h3
  have c := abs_le.mp h42
  have d := abs_le.mp h23
  constructor <;> nlinarith [a.1, a.2, b.1, b.2, c.1, c.2, d.1, d.2]

theorem required_counterterm (a l v m : ℝ) :
    m ≤ a-12*l*v ↔ m+12*l*v ≤ a := by constructor <;> intro h <;> linarith

end MathOS.MultiscaleEffectiveRG

#print axioms MathOS.MultiscaleEffectiveRG.schur_margin
#print axioms MathOS.MultiscaleEffectiveRG.shell_curvature_positive
#print axioms MathOS.MultiscaleEffectiveRG.shell_composition
#print axioms MathOS.MultiscaleEffectiveRG.cumulant_six_bound
#print axioms MathOS.MultiscaleEffectiveRG.required_counterterm
