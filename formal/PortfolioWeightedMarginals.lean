import Lean

/- Finite weighted scenario algebra. Lists may repeat scenarios; each
   occurrence contributes its own nonnegative Nat weight. -/
namespace PortfolioWeightedMarginals

def total {α : Type} (f : α → Nat) : List α → Nat
  | [] => 0
  | x :: xs => f x + total f xs

theorem total_mono {α : Type} (xs : List α) (f g : α → Nat)
    (h : ∀ x, f x ≤ g x) : total f xs ≤ total g xs := by
  induction xs with
  | nil => simp [total]
  | cons x xs ih =>
    exact Nat.add_le_add (h x) ih

theorem total_add {α : Type} (xs : List α) (f g : α → Nat) :
    total (fun x => f x + g x) xs = total f xs + total g xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [total, ih]
    ac_rfl

def gainAt (weight : Nat) (base extra : Bool) : Nat :=
  if base then 0 else if extra then weight else 0

theorem gainAt_union (weight : Nat) (base left right : Bool) :
    gainAt weight base (left || right) ≤
      gainAt weight base left + gainAt weight base right := by
  cases base <;> cases left <;> cases right <;> simp [gainAt] <;> omega

def coveredBy {R S : Type} (covers : R → S → Bool) (s : S) :
    List R → Bool
  | [] => false
  | r :: rs => covers r s || coveredBy covers s rs

def marginal {S : Type} (scenarios : List S) (weight : S → Nat)
    (base extra : S → Bool) : Nat :=
  total (fun s => gainAt (weight s) (base s) (extra s)) scenarios

theorem weighted_marginal_union_le {R S : Type}
    (routes : List R) (scenarios : List S) (weight : S → Nat)
    (base : S → Bool) (covers : R → S → Bool) :
    marginal scenarios weight base (fun s => coveredBy covers s routes) ≤
      total (fun r => marginal scenarios weight base (covers r)) routes := by
  induction routes with
  | nil =>
    have h : ∀ xs : List S,
        total (fun s => gainAt (weight s) (base s) false) xs = 0 := by
      intro xs
      induction xs with
      | nil => rfl
      | cons s xs ih =>
        have hz : gainAt (weight s) (base s) false = 0 := by
          cases base s <;> rfl
        simp only [total, hz, ih, Nat.zero_add]
    simpa [marginal, coveredBy, total] using Nat.le_of_eq (h scenarios)
  | cons r rs ih =>
    change marginal scenarios weight base
        (fun s => covers r s || coveredBy covers s rs) ≤
      marginal scenarios weight base (covers r) +
        total (fun q => marginal scenarios weight base (covers q)) rs
    have h := total_mono scenarios
      (fun s => gainAt (weight s) (base s)
        (covers r s || coveredBy covers s rs))
      (fun s => gainAt (weight s) (base s) (covers r s) +
        gainAt (weight s) (base s) (coveredBy covers s rs))
      (fun s => gainAt_union (weight s) (base s) (covers r s)
        (coveredBy covers s rs))
    rw [total_add] at h
    exact Nat.le_trans h (Nat.add_le_add_left ih _)

theorem total_le_length_mul {α : Type} (xs : List α) (f : α → Nat)
    (cap : Nat) (h : ∀ x, f x ≤ cap) :
    total f xs ≤ xs.length * cap := by
  induction xs with
  | nil => simp [total]
  | cons x xs ih =>
    simp only [total, List.length_cons, Nat.add_mul, Nat.one_mul]
    rw [Nat.add_comm (xs.length * cap) cap]
    exact Nat.add_le_add (h x) ih

theorem weighted_marginal_cap {R S : Type}
    (routes : List R) (scenarios : List S) (weight : S → Nat)
    (base : S → Bool) (covers : R → S → Bool) (k cap : Nat)
    (hk : routes.length ≤ k)
    (hc : ∀ r, marginal scenarios weight base (covers r) ≤ cap) :
    marginal scenarios weight base (fun s => coveredBy covers s routes) ≤
      k * cap :=
  Nat.le_trans (weighted_marginal_union_le routes scenarios weight base covers)
    (Nat.le_trans (total_le_length_mul routes _ cap hc)
      (Nat.mul_le_mul_right cap hk))

#print axioms weighted_marginal_union_le
#print axioms weighted_marginal_cap
end PortfolioWeightedMarginals
