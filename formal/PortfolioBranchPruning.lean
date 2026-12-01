import PortfolioExecutableCertificate

namespace PortfolioBranchPruning
open PortfolioExecutableCertificate PortfolioWeightedMarginals

theorem covered_append (s : Scenario) (a b : List Nat) :
    coveredBy survives s (a ++ b) =
      (coveredBy survives s a || coveredBy survives s b) := by
  induction a with
  | nil => rfl
  | cons r rs ih =>
    change (survives r s || coveredBy survives s (rs ++ b)) =
      ((survives r s || coveredBy survives s rs) || coveredBy survives s b)
    rw [ih]
    cases survives r s <;> rfl

theorem covered_iff (s : Scenario) (rs : List Nat) :
    coveredBy survives s rs = true ↔
      ∃ r ∈ rs, survives r s = true := by
  induction rs with
  | nil => simp [coveredBy]
  | cons r rs ih =>
    constructor
    · intro h
      have hh : survives r s = true ∨ coveredBy survives s rs = true := by
        simpa [coveredBy] using h
      rcases hh with hl | hr
      · exact ⟨r, by simp, hl⟩
      · obtain ⟨q, hq, hv⟩ := ih.mp hr
        exact ⟨q, List.mem_cons_of_mem r hq, hv⟩
    · rintro ⟨q, hq, hv⟩
      rcases List.mem_cons.mp hq with he | ht
      · subst q
        simp [coveredBy, hv]
      · have hr := ih.mpr ⟨q, ht, hv⟩
        simp [coveredBy, hr]

theorem score_subset (m : Model) (a b : List Nat)
    (h : ∀ r ∈ a, r ∈ b) : score m a ≤ score m b := by
  unfold score
  apply total_mono
  intro s
  cases ha : coveredBy survives s a with
  | false => simp [ha]
  | true =>
    obtain ⟨r, hr, hv⟩ := (covered_iff s a).mp ha
    have hb := (covered_iff s b).mpr ⟨r, h r hr, hv⟩
    simp [ha, hb]

theorem append_score_le (m : Model) (a b : List Nat) :
    score m (a ++ b) ≤ score m a +
      marginal m.scenarios Scenario.weight
        (fun s => coveredBy survives s a)
        (fun s => coveredBy survives s b) := by
  unfold score marginal
  rw [← total_add]
  apply total_mono
  intro s
  rw [covered_append]
  cases ha : coveredBy survives s a <;>
    cases hb : coveredBy survives s b <;> simp [gainAt, ha, hb]

structure BranchCertificate where
  fixed : List Nat
  remaining : List Nat
  cap : Nat
  upper : Nat

def branchCheck (m : Model) (k : Nat) (c : BranchCertificate) : Bool :=
  decide (c.fixed.length ≤ k) &&
    (allRows (fun r => decide (gain m c.fixed r ≤ c.cap)) c.remaining &&
     decide (c.upper = min (score m (c.fixed ++ c.remaining))
       (score m c.fixed + (k - c.fixed.length) * c.cap)))

/-- A local branch bound, not a correctness theorem for the search tree. -/
theorem branch_check_sound (m : Model) (k : Nat) (c : BranchCertificate)
    (h : branchCheck m k c = true) (extra : List Nat)
    (hlen : c.fixed.length + extra.length ≤ k)
    (hmem : ∀ r ∈ extra, r ∈ c.remaining) :
    score m (c.fixed ++ extra) ≤ c.upper := by
  have hh : c.fixed.length ≤ k ∧
      (allRows (fun r => decide (gain m c.fixed r ≤ c.cap)) c.remaining = true ∧
      c.upper = min (score m (c.fixed ++ c.remaining))
        (score m c.fixed + (k - c.fixed.length) * c.cap)) := by
    simpa [branchCheck] using h
  have hc : ∀ r ∈ extra, gain m c.fixed r ≤ c.cap := by
    intro r hr
    exact of_decide_eq_true (allRows_sound _ _ hh.2.1 r (hmem r hr))
  have hg := weighted_marginal_union_le extra m.scenarios Scenario.weight
    (fun s => coveredBy survives s c.fixed) survives
  change marginal m.scenarios Scenario.weight
    (fun s => coveredBy survives s c.fixed)
    (fun s => coveredBy survives s extra) ≤ total (gain m c.fixed) extra at hg
  have ht := bounded_total extra (gain m c.fixed) c.cap hc
  have hsize : extra.length ≤ k - c.fixed.length := by omega
  have hmax : score m (c.fixed ++ extra) ≤
      score m c.fixed + (k - c.fixed.length) * c.cap := by
    calc
      score m (c.fixed ++ extra) ≤ score m c.fixed +
          marginal m.scenarios Scenario.weight
            (fun s => coveredBy survives s c.fixed)
            (fun s => coveredBy survives s extra) := append_score_le m _ _
      _ ≤ score m c.fixed + total (gain m c.fixed) extra :=
        Nat.add_le_add_left hg _
      _ ≤ score m c.fixed + extra.length * c.cap :=
        Nat.add_le_add_left ht _
      _ ≤ score m c.fixed + (k - c.fixed.length) * c.cap :=
        Nat.add_le_add_left (Nat.mul_le_mul_right c.cap hsize) _
  have hall : score m (c.fixed ++ extra) ≤ score m (c.fixed ++ c.remaining) := by
    apply score_subset
    intro r hr
    rcases List.mem_append.mp hr with hl | he
    · exact List.mem_append.mpr (Or.inl hl)
    · exact List.mem_append.mpr (Or.inr (hmem r he))
  rw [hh.2.2]
  omega

theorem prune_sound (score upper incumbent : Nat)
    (hbound : score ≤ upper) (hprune : upper ≤ incumbent) :
    score ≤ incumbent := Nat.le_trans hbound hprune

#print axioms branch_check_sound
#print axioms prune_sound
end PortfolioBranchPruning
