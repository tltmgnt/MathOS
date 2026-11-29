import Mathlib

namespace MathOS.ModularIwasawa

/-- Characteristic polynomial of the companion action. -/
theorem companion_polynomial (x a p : ℤ) :
    x*(x-a)-(-p)*1=x^2-a*x+p := by ring

/-- The companion recurrence is compatible with the quadratic relation. -/
theorem companion_recurrence (a p x y : ℤ) :
    a*(a*x-p*y)-p*x=(a^2-p)*x-a*p*y := by ring

/-- A weight two Hecke coefficient at an index divisible by p. -/
theorem hecke_recurrence (a b c p : ℤ) (h : c=a*b-p) :
    c+p=a*b := by linarith

/-- Regularization cancels the fractional Bernoulli denominators. -/
theorem bernoulli_regularization (a b c m k : ℚ) (hm : m≠0)
    (h : a-c*b=k*m) :
    (a/m-1/2)-c*(b/m-1/2)=k+(c-1)/2 := by
  calc
    (a/m-1/2)-c*(b/m-1/2)=(a-c*b)/m+(c-1)/2 := by ring
    _=k+(c-1)/2 := by rw [h, mul_div_cancel_right₀ _ hm]

/-- Congruent inputs have congruent products. -/
theorem product_difference (a b c d m u v : ℤ)
    (ha : a-c=m*u) (hb : b-d=m*v) :
    a*b-c*d=m*(u*b+c*v) := by
  calc
    a*b-c*d=(a-c)*b+c*(b-d) := by ring
    _=m*(u*b+c*v) := by rw [ha,hb]; ring

/-- Coefficient divisibility is preserved by finite summation. -/
theorem sum_divisibility {I : Type*} (s : Finset I) (m : ℤ) (f : I → ℤ)
    (h : ∀ i ∈ s, m ∣ f i) : m ∣ ∑ i ∈ s, f i := by
  exact Finset.dvd_sum h

end MathOS.ModularIwasawa

#print axioms MathOS.ModularIwasawa.companion_polynomial
#print axioms MathOS.ModularIwasawa.companion_recurrence
#print axioms MathOS.ModularIwasawa.hecke_recurrence
#print axioms MathOS.ModularIwasawa.bernoulli_regularization
#print axioms MathOS.ModularIwasawa.product_difference
#print axioms MathOS.ModularIwasawa.sum_divisibility
