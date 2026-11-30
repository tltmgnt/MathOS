import Mathlib

namespace MathOS.CubicalSurfaceRG

theorem incidence_degree (d : ℕ) (hd : 2 ≤ d) :
    4*(2*(d-1)-1) = 8*d-12 := by omega

theorem kp_rate_cap (r b D : ℝ) (_hr : 0 ≤ r) (_hb : 0 < b)
    (_hD : 0 ≤ D) (h : 3*b*r*(D^2+D+1) ≤ 1) :
    (D+1)*(3*b*r) ≤ 1-D^2*(3*b*r) := by nlinarith

theorem two_path_telescoping {G : Type*} [Group G] (a b c d : G) :
    (a*b⁻¹)*(b*c⁻¹)*(c*d⁻¹) = a*d⁻¹ := by group

theorem cube_path_identity {G : Type*} [Group G] (a b c d e f : G) :
    (a*b⁻¹)*(b*c⁻¹)*(c*d⁻¹) = (a*e⁻¹)*(e*f⁻¹)*(f*d⁻¹) := by group

theorem pair_bound (t u z : ℝ) (hz : |z| ≤ 1) :
    |t*u*z/4| ≤ |t*u|/4 := by
  rw [abs_div, abs_mul (t*u) z, abs_of_nonneg (by norm_num : (0:ℝ) ≤ 4)]
  apply div_le_div_of_nonneg_right _ (by norm_num)
  simpa using mul_le_mul_of_nonneg_left hz (abs_nonneg (t*u))

theorem area_mark_monotone (b : ℝ) (h : 1 ≤ b) (a n : ℕ) (hn : a ≤ n) :
    b^a ≤ b^n := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hn
  rw [pow_add]
  have hk : 1 ≤ b^k := one_le_pow₀ h
  simpa using mul_le_mul_of_nonneg_left hk (pow_nonneg (by linarith : 0 ≤ b) a)

end MathOS.CubicalSurfaceRG

#print axioms MathOS.CubicalSurfaceRG.incidence_degree
#print axioms MathOS.CubicalSurfaceRG.kp_rate_cap
#print axioms MathOS.CubicalSurfaceRG.two_path_telescoping
#print axioms MathOS.CubicalSurfaceRG.cube_path_identity
#print axioms MathOS.CubicalSurfaceRG.pair_bound
#print axioms MathOS.CubicalSurfaceRG.area_mark_monotone
