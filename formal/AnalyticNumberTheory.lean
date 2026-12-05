import Mathlib.NumberTheory.LSeries.Dirichlet

namespace MathOS.AnalyticNumberTheory

/-- Exact library contract for the absolutely convergent Dirichlet series. -/
theorem zeta_series {s : ℂ} (hs : 1 < s.re) :
    riemannZeta s = ∑' n : ℕ, 1 / (n + 1 : ℂ) ^ s :=
  zeta_eq_tsum_one_div_nat_add_one_cpow hs

/-- Known nonvanishing theorem, not a new zero-free region. -/
theorem right_half_plane_nonzero {s : ℂ} (hs : 1 < s.re) :
    riemannZeta s ≠ 0 :=
  riemannZeta_ne_zero_of_one_lt_re hs

theorem trivial_zero (n : ℕ) :
    riemannZeta (-2 * (n + 1)) = 0 :=
  riemannZeta_neg_two_mul_nat_add_one n

theorem completed_symmetry (s : ℂ) :
    completedRiemannZeta₀ (1 - s) = completedRiemannZeta₀ s :=
  completedRiemannZeta₀_one_sub s

/-- The actual infinite-domain target remains an obligation, not an axiom. -/
theorem rh_contract : RiemannHypothesis ↔
    ∀ (s : ℂ), riemannZeta s = 0 →
      (¬ ∃ n : ℕ, s = -2 * (n + 1)) → s ≠ 1 → s.re = 1 / 2 :=
  Iff.rfl

end MathOS.AnalyticNumberTheory

#print axioms MathOS.AnalyticNumberTheory.zeta_series
#print axioms MathOS.AnalyticNumberTheory.right_half_plane_nonzero
#print axioms MathOS.AnalyticNumberTheory.trivial_zero
#print axioms MathOS.AnalyticNumberTheory.completed_symmetry
#print axioms MathOS.AnalyticNumberTheory.rh_contract
