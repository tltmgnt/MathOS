import Mathlib

namespace MathOS.SchemeHodge

theorem localization_unit {R : Type*} [CommRing R] (f t : R)
    (h : t*f=1) : IsUnit f := by
  exact isUnit_of_mul_eq_one f t (by rw [mul_comm, h])

theorem saturation_consequence {R : Type*} [CommRing R] (I : Ideal R)
    (f t g : R) (h : t*f=1) (k : ℕ) (hg : f^k*g ∈ I) :
    g ∈ I := by
  have hh : t^k*f^k=1 := by rw [← mul_pow, h, one_pow]
  have hm := I.mul_mem_left (t^k) hg
  rwa [← mul_assoc, hh, one_mul] at hm

theorem alternating_triangle (a b c : ℚ) :
    (c-b)-(c-a)+(b-a)=0 := by ring

theorem primitive_sign_example (a : ℚ) :
    -(2*a*(-a))=2*a^2 := by ring

theorem positive_pairing (a : ℝ) (ha : 0 < a) (x : ℝ) (hx : x ≠ 0) :
    0 < a*x^2 := mul_pos ha (sq_pos_of_ne_zero hx)

end MathOS.SchemeHodge

#print axioms MathOS.SchemeHodge.localization_unit
#print axioms MathOS.SchemeHodge.saturation_consequence
#print axioms MathOS.SchemeHodge.alternating_triangle
#print axioms MathOS.SchemeHodge.primitive_sign_example
#print axioms MathOS.SchemeHodge.positive_pairing
