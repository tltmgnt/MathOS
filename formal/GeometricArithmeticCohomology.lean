import Mathlib

open scoped BigOperators
open Bundle

namespace MathOS.GeometricArithmeticCohomology

/-- Actual Mathlib fiber-bundle local trivialization membership. -/
theorem local_bundle_chart {B F : Type*} [TopologicalSpace B] [TopologicalSpace F]
    (E : B → Type*) [TopologicalSpace (TotalSpace F E)]
    [∀ b, TopologicalSpace (E b)] [FiberBundle F E] (b : B) :
    b ∈ (trivializationAt F E b).baseSet :=
  mem_baseSet_trivializationAt F E b

/-- A change of trivialization preserves the triangle cocycle. -/
theorem gauge_cocycle {A : Type*} [AddCommGroup A]
    (a b c u v w : A) (h : a+b=c) :
    (a+v-u)+(b+w-v)=c+w-u := by
  calc
    (a+v-u)+(b+w-v) = (a+b)+w-u := by abel
    _ = c+w-u := by rw [h]

/-- A sign/cyclic holonomy along a triangle is zero after a gauge change. -/
theorem gauge_triangle {A : Type*} [AddCommGroup A]
    (a b c u v w : A) (h : a+b-c=0) :
    (a+v-u)+(b+w-v)-(c+w-u)=0 := by
  calc
    (a+v-u)+(b+w-v)-(c+w-u)=a+b-c := by abel
    _=0 := h

/-- The actual exterior-algebra generator has square zero. -/
theorem exterior_square_zero {M : Type*} [AddCommGroup M] [Module ℚ M] (v : M) :
    ExteriorAlgebra.ι ℚ v * ExteriorAlgebra.ι ℚ v = 0 :=
  ExteriorAlgebra.ι_sq_zero v

/-- Polynomial partial differentiation satisfies the Leibniz identity. -/
theorem polynomial_leibniz {I : Type*} (i : I) (f g : MvPolynomial I ℚ) :
    MvPolynomial.pderiv i (f*g) =
      MvPolynomial.pderiv i f*g+f*MvPolynomial.pderiv i g :=
  MvPolynomial.pderiv_mul

/-- In an additive differential complex, d(A+dφ)=dA. -/
theorem abelian_curvature {U V W : Type*}
    [AddCommGroup U] [AddCommGroup V] [AddCommGroup W]
    (d : U →+ V) (e : V →+ W) (h : ∀ x, e (d x)=0)
    (A : V) (φ : U) : e (A+d φ)=e A := by
  rw [map_add, h, add_zero]

/-- A contracting homotopy supplies an actual primitive of a cocycle.
    The radial polynomial operator is not itself refined in this file. -/
theorem contraction_exact {U V W : Type*}
    [AddCommGroup U] [AddCommGroup V] [AddCommGroup W]
    (d : U →+ V) (e : V →+ W) (p : V →+ U) (q : W →+ V)
    (h : ∀ x, d (p x)+q (e x)=x) (v : V) (hv : e v=0) :
    d (p v)=v := by
  have hh := h v
  rwa [hv, map_zero, add_zero] at hh

/-- The finite cyclic scalar norm telescopes over any commutative ring. -/
theorem cyclic_norm_identity {R : Type*} [CommRing R] (t : R) (m : ℕ) :
    (t-1)*(∑ i ∈ Finset.range m, t^i)=t^m-1 := by
  induction m with
  | zero => simp
  | succ m ih =>
    rw [Finset.sum_range_succ, pow_succ]
    calc
      (t-1)*((∑ i ∈ Finset.range m, t^i)+t^m) =
          (t-1)*(∑ i ∈ Finset.range m, t^i)+(t-1)*t^m := by ring
      _ = t^m*t-1 := by rw [ih]; ring

/-- The algebraic Whitney product calculation is invariant under regrouping.
    This is a ring identity, not a formal construction of Chern classes. -/
theorem split_whitney {R : Type*} [CommRing R] (a b c : R) :
    ((1+a)*(1+b))*(1+c)=(1+a)*((1+b)*(1+c)) := by ring

end MathOS.GeometricArithmeticCohomology

#print axioms MathOS.GeometricArithmeticCohomology.local_bundle_chart
#print axioms MathOS.GeometricArithmeticCohomology.gauge_cocycle
#print axioms MathOS.GeometricArithmeticCohomology.gauge_triangle
#print axioms MathOS.GeometricArithmeticCohomology.exterior_square_zero
#print axioms MathOS.GeometricArithmeticCohomology.polynomial_leibniz
#print axioms MathOS.GeometricArithmeticCohomology.abelian_curvature
#print axioms MathOS.GeometricArithmeticCohomology.contraction_exact
#print axioms MathOS.GeometricArithmeticCohomology.cyclic_norm_identity
#print axioms MathOS.GeometricArithmeticCohomology.split_whitney
