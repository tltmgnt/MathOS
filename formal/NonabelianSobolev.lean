import Mathlib

open scoped BigOperators

namespace MathOS.NonabelianSobolev

/-- Expanded Bianchi identity in an associative algebra after applying
the graded Leibniz rule to d(A*A) and using d^2 A=0. -/
theorem bianchi_algebra {R : Type*} [Ring R] (A dA : R) :
    (dA*A-A*dA)+A*(dA+A*A)-(dA+A*A)*A=0 := by
  noncomm_ring

/-- The matrix trace kills a commutator (actual Mathlib trace). -/
theorem trace_commutator {I : Type*} [Fintype I] [DecidableEq I]
    (A B : Matrix I I ℚ) : Matrix.trace (A*B-B*A)=0 := by
  rw [Matrix.trace_sub, Matrix.trace_mul_comm A B, sub_self]

/-- Conjugation by an invertible matrix preserves the trace. -/
theorem trace_conjugation {I : Type*} [Fintype I] [DecidableEq I]
    (g h F : Matrix I I ℚ) (hg : g*h=1) :
    Matrix.trace (h*F*g)=Matrix.trace F := by
  calc
    Matrix.trace (h*F*g) = Matrix.trace (g*(h*F)) := Matrix.trace_mul_comm _ _
    _ = Matrix.trace F := by rw [← mul_assoc, hg, one_mul]

/-- The linear path curvature expansion after applying d to A+tB. -/
theorem curvature_path {R : Type*} [Ring R] (A B dA dB : R) :
    dA+dB+(A+B)*(A+B) =
      (dA+A*A)+(dB+A*B+B*A)+B*B := by
  noncomm_ring

/-- Orthogonal time/space errors add as squared Hilbert errors. -/
theorem squared_error_budget (tail time ε : ℝ)
    (ht : tail < ε^2/4) (hh : time < ε^2/4) (he : 0 < ε) :
    tail+time < ε^2 := by
  have hp : 0 < ε^2 := by positivity
  linarith

/-- Weighted omitted coefficients are controlled by the higher energy. -/
theorem weighted_tail {I : Type*} (s : Finset I) (w x : I → ℝ)
    (c : ℝ) (h : ∀ i ∈ s, c ≤ w i) :
    c*(∑ i ∈ s, x i^2) ≤ ∑ i ∈ s, w i*x i^2 := by
  rw [Finset.mul_sum]
  exact Finset.sum_le_sum (fun i hi => mul_le_mul_of_nonneg_right (h i hi) (sq_nonneg _))

/-- Elementary bound used after the L2 Cauchy-Schwarz product estimate. -/
theorem product_error (B e a b c d : ℝ) (hB : 0 ≤ B) (he : 0 ≤ e)
    (ha : 0 ≤ a) (hc : 0 ≤ c) (hab : a ≤ B) (hbb : b ≤ e)
    (hcb : c ≤ B) (hdb : d ≤ e) :
    a*b+c*d ≤ 2*B*e := by
  have h1 : a*b ≤ B*e :=
    le_trans (mul_le_mul_of_nonneg_left hbb ha) (mul_le_mul_of_nonneg_right hab he)
  have h2 : c*d ≤ B*e :=
    le_trans (mul_le_mul_of_nonneg_left hdb hc) (mul_le_mul_of_nonneg_right hcb he)
  linarith

/-- Nonzero Laurent modes have an invertible rational squared norm. -/
theorem mode_contraction_scalar (q a : ℚ) (h : q ≠ 0) :
    q*(a/q)=a := by
  field_simp

/-- A checked homotopy identity gives a primitive after subtracting the
zero mode. This is not the full global comparison theorem. -/
theorem zero_mode_representative {U V W : Type*}
    [AddCommGroup U] [AddCommGroup V] [AddCommGroup W]
    (d : U →+ V) (e : V →+ W) (p : V →+ U) (q : W →+ V)
    (z : V →+ V) (h : ∀ x, d (p x)+q (e x)=x-z x)
    (v : V) (hv : e v=0) : d (p v)=v-z v := by
  have hh := h v
  rwa [hv, map_zero, add_zero] at hh

end MathOS.NonabelianSobolev

#print axioms MathOS.NonabelianSobolev.bianchi_algebra
#print axioms MathOS.NonabelianSobolev.trace_commutator
#print axioms MathOS.NonabelianSobolev.trace_conjugation
#print axioms MathOS.NonabelianSobolev.curvature_path
#print axioms MathOS.NonabelianSobolev.squared_error_budget
#print axioms MathOS.NonabelianSobolev.weighted_tail
#print axioms MathOS.NonabelianSobolev.product_error
#print axioms MathOS.NonabelianSobolev.mode_contraction_scalar
#print axioms MathOS.NonabelianSobolev.zero_mode_representative
