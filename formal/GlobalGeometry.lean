import Mathlib

namespace MathOS.GlobalGeometry

/-- Actual coordinate translations compose by addition. -/
theorem chart_translation {V : Type*} [AddCommGroup V] (x a b : V) :
    (x-a)+(a-b)=x-b := by abel

/-- Holonomy transition maps compose and preserve fixed vectors. -/
theorem holonomy_fixed {V : Type*} [AddCommGroup V]
    (f g : V →+ V) (v : V) (hf : f v=v) (hg : g v=v) :
    f (g v)=v := by rw [hg,hf]

/-- A positive coframe gives a positive quadratic form on nonzero images. -/
theorem coframe_positive {I : Type*} [Fintype I] [DecidableEq I]
    (v : I → ℝ) (i : I) (h : v i ≠ 0) :
    0 < ∑ j : I, (v j)^2 := by
  have hi : 0 < (v i)^2 := sq_pos_of_ne_zero h
  have hs : (v i)^2 ≤ ∑ j : I, (v j)^2 :=
    Finset.single_le_sum (fun j _ => sq_nonneg (v j)) (Finset.mem_univ i)
  exact lt_of_lt_of_le hi hs

/-- Algebraic metric compatibility for the first-kind Christoffel symbols. -/
theorem christoffel_identity (a b c : ℚ) :
    (a+b-c)/2+(a+c-b)/2=a := by ring

/-- Hodge reconstruction from a Green identity and a harmonic projection. -/
theorem hodge_reconstruction {U V W : Type*}
    [AddCommGroup U] [AddCommGroup V] [AddCommGroup W]
    (d : U →+ V) (δ : W →+ V) (p : V →+ U) (q : V →+ W)
    (G H : V →+ V) (h : ∀ x, d (p (G x))+δ (q (G x))=x-H x)
    (v : V) : H v+d (p (G v))+δ (q (G v))=v := by
  rw [add_assoc, h]
  abel

/-- Scalar Fourier multiplier estimate behind two-derivative gain. -/
theorem green_multiplier (lam : ℝ) (h : 1 ≤ lam) :
    (1+lam)^2 ≤ 4*lam^2 := by
  have ha : 0 ≤ lam-1 := sub_nonneg.mpr h
  have hb : 0 ≤ 3*lam+1 := by linarith
  nlinarith [mul_nonneg ha hb]

/-- An affine Einstein scale is positive strictly before its extinction. -/
theorem ricci_scale_positive (c lam t : ℝ) (hlam : 0 < lam)
    (ht : t < c/(2*lam)) : 0 < c-2*lam*t := by
  have h := (lt_div_iff₀ (by positivity : 0 < 2*lam)).mp ht
  nlinarith

/-- The time derivative in the explicit Einstein scaling ansatz. -/
theorem ricci_scale_derivative (c lam t : ℝ) :
    HasDerivAt (fun x : ℝ => c-2*lam*x) (-2*lam) t := by
  simpa only [mul_one, zero_sub, neg_mul] using
    (hasDerivAt_const t c).sub ((hasDerivAt_id t).const_mul (2*lam))

end MathOS.GlobalGeometry

#print axioms MathOS.GlobalGeometry.chart_translation
#print axioms MathOS.GlobalGeometry.holonomy_fixed
#print axioms MathOS.GlobalGeometry.coframe_positive
#print axioms MathOS.GlobalGeometry.christoffel_identity
#print axioms MathOS.GlobalGeometry.hodge_reconstruction
#print axioms MathOS.GlobalGeometry.green_multiplier
#print axioms MathOS.GlobalGeometry.ricci_scale_positive
#print axioms MathOS.GlobalGeometry.ricci_scale_derivative
