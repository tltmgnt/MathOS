import PortfolioWeightedMarginals

namespace PortfolioExecutableCertificate
open PortfolioWeightedMarginals

structure Scenario where
  weight : Nat
  live : List Nat

structure Model where
  routes : List Nat
  scenarios : List Scenario

structure Certificate where
  selected : List Nat
  lower : Nat
  cap : Nat
  upper : Nat

def survives (r : Nat) (s : Scenario) : Bool := s.live.contains r

def score (m : Model) (rs : List Nat) : Nat :=
  total (fun s => if coveredBy survives s rs then s.weight else 0) m.scenarios

def gain (m : Model) (rs : List Nat) (r : Nat) : Nat :=
  marginal m.scenarios Scenario.weight
    (fun s => coveredBy survives s rs) (survives r)

def allRows {α : Type} (p : α → Bool) : List α → Bool
  | [] => true
  | x :: xs => p x && allRows p xs

theorem allRows_sound {α : Type} (p : α → Bool) (xs : List α) :
    allRows p xs = true → ∀ x ∈ xs, p x = true := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    intro h x hm
    have hs : p a = true ∧ allRows p xs = true := by
      simpa [allRows] using h
    rcases List.mem_cons.mp hm with he | ht
    · subst x
      exact hs.1
    · exact ih hs.2 x ht

def Feasible (m : Model) (k : Nat) (rs : List Nat) : Prop :=
  rs.length ≤ k ∧ ∀ r ∈ rs, r ∈ m.routes

def check (m : Model) (k : Nat) (c : Certificate) : Bool :=
  decide (c.selected.length ≤ k) &&
  (allRows (fun r => decide (r ∈ m.routes)) c.selected &&
  (decide (c.lower = score m c.selected) &&
  (allRows (fun r => decide (gain m c.selected r ≤ c.cap)) m.routes &&
    decide (c.upper = c.lower + k * c.cap))))

theorem bounded_total {α : Type} (xs : List α) (f : α → Nat)
    (cap : Nat) (h : ∀ x ∈ xs, f x ≤ cap) :
    total f xs ≤ xs.length * cap := by
  induction xs with
  | nil => simp [total]
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht : ∀ y ∈ xs, f y ≤ cap := by
      intro y hy
      exact h y (List.mem_cons_of_mem x hy)
    calc
      total f (x :: xs) = f x + total f xs := rfl
      _ ≤ cap + xs.length * cap := Nat.add_le_add hx (ih ht)
      _ = (x :: xs).length * cap := by
        simp [Nat.add_mul, Nat.add_comm]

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

theorem check_sound (m : Model) (k : Nat) (c : Certificate)
    (h : check m k c = true) :
    Feasible m k c.selected ∧ c.lower = score m c.selected ∧
      ∀ other, Feasible m k other → score m other ≤ c.upper := by
  have hh : c.selected.length ≤ k ∧
      (allRows (fun r => decide (r ∈ m.routes)) c.selected = true ∧
      (c.lower = score m c.selected ∧
      (allRows (fun r => decide (gain m c.selected r ≤ c.cap)) m.routes = true ∧
       c.upper = c.lower + k * c.cap))) := by
    simpa [check] using h
  rcases hh with ⟨hlen, hmem, hscore, hcap, hu⟩
  have hs : Feasible m k c.selected := by
    refine ⟨hlen, ?_⟩
    intro r hr
    have hp := allRows_sound (fun r => decide (r ∈ m.routes))
      c.selected hmem r hr
    exact of_decide_eq_true hp
  refine ⟨hs, hscore, ?_⟩
  intro other ho
  have hm : ∀ r ∈ other, gain m c.selected r ≤ c.cap := by
    intro r hr
    have hp := allRows_sound
      (fun r => decide (gain m c.selected r ≤ c.cap))
      m.routes hcap r (ho.2 r hr)
    exact of_decide_eq_true hp
  have hsum := bounded_total other (gain m c.selected) c.cap hm
  have hgain := weighted_marginal_union_le other m.scenarios
    Scenario.weight (fun s => coveredBy survives s c.selected) survives
  change marginal m.scenarios Scenario.weight
      (fun s => coveredBy survives s c.selected)
      (fun s => coveredBy survives s other) ≤
      total (gain m c.selected) other at hgain
  calc
    score m other ≤ score m c.selected +
        marginal m.scenarios Scenario.weight
          (fun s => coveredBy survives s c.selected)
          (fun s => coveredBy survives s other) :=
      score_le_base_gain m c.selected other
    _ ≤ score m c.selected + total (gain m c.selected) other :=
      Nat.add_le_add_left hgain _
    _ ≤ score m c.selected + other.length * c.cap :=
      Nat.add_le_add_left hsum _
    _ ≤ score m c.selected + k * c.cap :=
      Nat.add_le_add_left (Nat.mul_le_mul_right c.cap ho.1) _
    _ = c.upper := by rw [hu, hscore]

#print axioms check_sound
end PortfolioExecutableCertificate
