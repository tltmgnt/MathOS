import Mathlib

open scoped BigOperators

namespace MathOS.NSSuitableEnergy

/-- The weighted square gives a dual lower bound for dissipation. -/
theorem weighted_minorant (a b w : ℝ) (hw : 0 ≤ w) :
    w*(2*a*b-b^2) ≤ w*a^2 := by
  nlinarith [mul_nonneg hw (sq_nonneg (a-b))]

/-- The same dual minorant holds for arbitrary finite weighted sums. -/
theorem finite_minorant {ι : Type*} (s : Finset ι) (a b w : ι → ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) :
    (∑ i ∈ s, w i*(2*a i*b i-(b i)^2)) ≤
      ∑ i ∈ s, w i*(a i)^2 := by
  exact Finset.sum_le_sum (fun i hi => weighted_minorant (a i) (b i) (w i) (hw i hi))

/-- Splitting the residual does not discard the unresolved work. -/
theorem defect_split (E D L F R H : ℝ)
    (h : E+D=L+F+R+H) :
    E+D-L-F=R+H := by linarith

/-- A strict fourth-power bound implies a strict cubic-error tolerance. -/
theorem fourth_bound (a b : ℝ) (ha : 0 ≤ a) (hb : 0 < b)
    (h : a^4 < b^4) : a < b := by
  by_contra! hn
  have hs : b^2 ≤ a^2 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr hn) (show 0 ≤ a+b by linarith)]
  have ht := mul_nonneg (sub_nonneg.mpr hs) (show 0 ≤ a^2+b^2 by positivity)
  nlinarith

/-- A local energy inequality transfers after flux and defect errors are bounded. -/
theorem passage_budget (D Dn R Rn eD eR eF : ℝ)
    (hd : D ≤ Dn+eD) (hr : Rn ≤ R+eR)
    (h : Dn ≤ Rn+eF) : D ≤ R+eD+eR+eF := by linarith

end MathOS.NSSuitableEnergy

#print axioms MathOS.NSSuitableEnergy.weighted_minorant
#print axioms MathOS.NSSuitableEnergy.finite_minorant
#print axioms MathOS.NSSuitableEnergy.defect_split
#print axioms MathOS.NSSuitableEnergy.fourth_bound
#print axioms MathOS.NSSuitableEnergy.passage_budget
