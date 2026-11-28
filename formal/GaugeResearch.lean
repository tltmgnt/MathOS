import Mathlib

namespace MathOS.GaugeResearch

/-- Link transformations telescope around an oriented closed plaquette. -/
theorem plaquette_covariance {G : Type*} [Group G]
    (a b c d u v w z : G) :
    (a*u*b⁻¹)*(b*v*c⁻¹)*(d*w*c⁻¹)⁻¹*(a*z*d⁻¹)⁻¹ =
      a*(u*v*w⁻¹*z⁻¹)*a⁻¹ := by
  group

/-- Matrix traces are invariant under conjugation by inverse matrices. -/
theorem trace_conjugation {n : Type*} [Fintype n] [DecidableEq n]
    (g h u : Matrix n n ℂ) (hg : h*g = 1) :
    Matrix.trace (g*u*h) = Matrix.trace u := by
  rw [Matrix.trace_mul_comm, ← mul_assoc, hg, one_mul]

/-- The local quadratic form used in a diagonal PSD factorization. -/
theorem weighted_square_nonnegative (d x : ℝ) (hd : 0 ≤ d) :
    0 ≤ d*x^2 :=
  mul_nonneg hd (sq_nonneg x)

/-- A positive quadratic-form lower bound excludes zero-energy vectors
    of positive norm in the specified sector. -/
theorem positive_sector (e d n : ℝ) (hd : 0 < d) (hn : 0 < n)
    (h : d*n ≤ e) : 0 < e :=
  lt_of_lt_of_le (mul_pos hd hn) h

end MathOS.GaugeResearch

#print axioms MathOS.GaugeResearch.plaquette_covariance
#print axioms MathOS.GaugeResearch.trace_conjugation
#print axioms MathOS.GaugeResearch.weighted_square_nonnegative
#print axioms MathOS.GaugeResearch.positive_sector
