import Mathlib

namespace MathOS.NonlinearPDE

/-- The Fourier weight base is submultiplicative. -/
theorem weight_base (x y : ℝ) :
    1 + |x+y| ≤ (1+|x|)*(1+|y|) := by
  nlinarith [abs_add x y, mul_nonneg (abs_nonneg x) (abs_nonneg y)]

/-- Difference-of-squares bound underlying the nonlinear Lipschitz estimate. -/
theorem square_lipschitz (x y : ℝ) :
    |x*x-y*y| ≤ (|x|+|y|)*|x-y| := by
  rw [show x*x-y*y = (x+y)*(x-y) by ring, abs_mul]
  exact mul_le_mul_of_nonneg_right (abs_add x y) (abs_nonneg _)

/-- The abstract residual plus nonlinear perturbation bound maps a ball into itself.
    Analytic bounds are hypotheses, not a formalization of the heat semigroup. -/
theorem ball_self_map {X : Type*} [MetricSpace X]
    (T : X → X) (v : X) (R D L : ℝ)
    (hD : dist (T v) v ≤ D)
    (hL : ∀ x, dist x v ≤ R → dist (T x) (T v) ≤ L)
    (hsmall : D+L ≤ R) :
    ∀ x, dist x v ≤ R → dist (T x) v ≤ R := by
  intro x hx
  calc
    dist (T x) v ≤ dist (T x) (T v) + dist (T v) v := dist_triangle _ _ _
    _ ≤ L+D := add_le_add (hL x hx) hD
    _ ≤ R := by linarith

/-- A scalar variational gap equals half the quadratic error. -/
theorem quadratic_energy_gap (lam f v u : ℝ) (h : lam*u=f) :
    (lam*v^2/2-f*v)-(lam*u^2/2-f*u) = lam*(v-u)^2/2 := by
  rw [← h]
  ring

/-- Positive elliptic coefficients dominate the H1 Fourier weight. -/
theorem elliptic_coercivity (mu nu k : ℝ) :
    min mu nu * (1+k^2) ≤ mu+nu*k^2 := by
  have h := mul_le_mul_of_nonneg_right (min_le_right mu nu) (sq_nonneg k)
  nlinarith [min_le_left mu nu]

end MathOS.NonlinearPDE

#print axioms MathOS.NonlinearPDE.weight_base
#print axioms MathOS.NonlinearPDE.square_lipschitz
#print axioms MathOS.NonlinearPDE.ball_self_map
#print axioms MathOS.NonlinearPDE.quadratic_energy_gap
#print axioms MathOS.NonlinearPDE.elliptic_coercivity
