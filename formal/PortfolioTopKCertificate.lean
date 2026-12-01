import PortfolioWeightedMarginals

namespace PortfolioTopKCertificate
open PortfolioWeightedMarginals

/-- An ordered finite candidate universe; competitors are selected by a mask. -/
def choose {R : Type} (pick : R → Bool) : List R → List R
  | [] => []
  | r :: rs => if pick r then r :: choose pick rs else choose pick rs

theorem threshold_cap {R : Type} (routes : List R) (pick : R → Bool)
    (g : R → Nat) (τ : Nat) :
    total g (choose pick routes) ≤
      (choose pick routes).length * τ + total (fun r => g r - τ) routes := by
  induction routes with
  | nil => simp [choose, total]
  | cons r rs ih =>
    cases hp : pick r <;>
      simp [choose, hp, total, Nat.add_mul] <;> omega

theorem weighted_threshold_cap {R S : Type}
    (routes : List R) (pick : R → Bool) (scenarios : List S)
    (weight : S → Nat) (base : S → Bool) (covers : R → S → Bool)
    (k τ : Nat) (hk : (choose pick routes).length ≤ k) :
    marginal scenarios weight base
        (fun s => coveredBy covers s (choose pick routes)) ≤
      k * τ + total (fun r => marginal scenarios weight base (covers r) - τ) routes := by
  let g := fun r => marginal scenarios weight base (covers r)
  calc
    marginal scenarios weight base
        (fun s => coveredBy covers s (choose pick routes)) ≤
        total g (choose pick routes) :=
      weighted_marginal_union_le (choose pick routes) scenarios weight base covers
    _ ≤ (choose pick routes).length * τ + total (fun r => g r - τ) routes :=
      threshold_cap routes pick g τ
    _ ≤ k * τ + total (fun r => g r - τ) routes :=
      Nat.add_le_add_right (Nat.mul_le_mul_right τ hk) _

structure Scenario where
  weight : Nat
  live : List Nat

structure Model where
  routes : List Nat
  scenarios : List Scenario

structure Certificate where
  selected : List Nat
  lower : Nat
  threshold : Nat
  upper : Nat

def survives (r : Nat) (s : Scenario) : Bool := s.live.contains r

def score (m : Model) (rs : List Nat) : Nat :=
  total (fun s => if coveredBy survives s rs then s.weight else 0) m.scenarios

def gain (m : Model) (base : List Nat) (r : Nat) : Nat :=
  marginal m.scenarios Scenario.weight
    (fun s => coveredBy survives s base) (survives r)

def chosen (m : Model) (c : Certificate) : List Nat :=
  choose (fun r => c.selected.contains r) m.routes

def residualCap (m : Model) (base : List Nat) (k τ : Nat) : Nat :=
  k * τ + total (fun r => gain m base r - τ) m.routes

def check (m : Model) (k : Nat) (c : Certificate) : Bool :=
  decide ((chosen m c).length ≤ k) &&
    (decide (c.lower = score m (chosen m c)) &&
     decide (c.upper = c.lower + residualCap m (chosen m c) k c.threshold))

theorem score_le_base_gain (m : Model) (base other : List Nat) :
    score m other ≤ score m base +
      marginal m.scenarios Scenario.weight
        (fun s => coveredBy survives s base)
        (fun s => coveredBy survives s other) := by
  unfold score marginal
  rw [← total_add]
  apply total_mono
  intro s
  cases hb : coveredBy survives s base <;>
    cases ho : coveredBy survives s other <;>
    simp [gainAt, hb, ho]

/-- The checker verifies a feasible lower witness and a universal upper
    bound over masks of the same finite route universe. No sort is trusted. -/
theorem check_sound (m : Model) (k : Nat) (c : Certificate)
    (h : check m k c = true) :
    (chosen m c).length ≤ k ∧
    c.lower = score m (chosen m c) ∧
    ∀ pick : Nat → Bool, (choose pick m.routes).length ≤ k →
      score m (choose pick m.routes) ≤ c.upper := by
  have hh : (chosen m c).length ≤ k ∧
      (c.lower = score m (chosen m c) ∧
       c.upper = c.lower + residualCap m (chosen m c) k c.threshold) := by
    simpa [check] using h
  refine ⟨hh.1, hh.2.1, ?_⟩
  intro pick hk
  have hm := weighted_threshold_cap m.routes pick m.scenarios
    Scenario.weight (fun s => coveredBy survives s (chosen m c))
    survives k c.threshold hk
  change marginal m.scenarios Scenario.weight
      (fun s => coveredBy survives s (chosen m c))
      (fun s => coveredBy survives s (choose pick m.routes)) ≤
    residualCap m (chosen m c) k c.threshold at hm
  calc
    score m (choose pick m.routes) ≤ score m (chosen m c) +
        marginal m.scenarios Scenario.weight
          (fun s => coveredBy survives s (chosen m c))
          (fun s => coveredBy survives s (choose pick m.routes)) :=
      score_le_base_gain m (chosen m c) (choose pick m.routes)
    _ ≤ score m (chosen m c) + residualCap m (chosen m c) k c.threshold :=
      Nat.add_le_add_left hm _
    _ = c.upper := by rw [hh.2.2, hh.2.1]

#print axioms threshold_cap
#print axioms weighted_threshold_cap
#print axioms check_sound
end PortfolioTopKCertificate
