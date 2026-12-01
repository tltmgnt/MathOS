import PortfolioPartitionCertificate
import PortfolioCapacityAllocation

namespace PortfolioComponentCertificate
open PortfolioExecutableCertificate PortfolioBranchPruning
open PortfolioPartitionCertificate PortfolioWeightedMarginals
open PortfolioCapacityAllocation

structure Entry where
  upper : Nat
  tree : Tree

structure Block where
  model : Model
  entries : List Entry

def entryAt : List Entry → Nat → Entry
  | [], _ => ⟨0, .leaf 0 0⟩
  | e :: _, 0 => e
  | _ :: es, n + 1 => entryAt es n

def localUpper (b : Block) (a : Nat) : Nat := (entryAt b.entries a).upper

def merge (a b : Model) : Model :=
  ⟨a.routes ++ b.routes, a.scenarios ++ b.scenarios⟩

def combined : List Block → Model
  | [] => ⟨[], []⟩
  | b :: bs => merge b.model (combined bs)

def crossFree (ss : List Scenario) (rs : List Nat) : Bool :=
  allRows (fun s => allRows (fun r => !survives r s) rs) ss

def localCheck (k : Nat) (b : Block) : Bool :=
  decide (b.entries.length = k + 1) &&
    allRows (fun a => treeCheck b.model a (localUpper b a) []
      b.model.routes (entryAt b.entries a).tree) (List.range (k + 1))

def blocksCheck (k : Nat) : List Block → Bool
  | [] => true
  | b :: bs =>
    localCheck k b &&
      (crossFree b.model.scenarios (combined bs).routes &&
       (crossFree (combined bs).scenarios b.model.routes &&
        blocksCheck k bs))

def upperBound : List Block → Nat → Nat
  | [], _ => 0
  | b :: bs, k => splitMax (localUpper b) (upperBound bs) k k

theorem total_append' {α : Type} (f : α → Nat) (xs ys : List α) :
    total f (xs ++ ys) = total f xs + total f ys := by
  induction xs with
  | nil => simp [total]
  | cons x xs ih =>
    change f x + total f (xs ++ ys) = (f x + total f xs) + total f ys
    rw [ih, Nat.add_assoc]

theorem total_congr' {α : Type} (f g : α → Nat) (xs : List α)
    (h : ∀ x ∈ xs, f x = g x) : total f xs = total g xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht : ∀ y ∈ xs, f y = g y := by
      intro y hy
      exact h y (List.mem_cons_of_mem x hy)
    simp only [total, hx, ih ht]

theorem pick_append' (p : Nat → Bool) (xs ys : List Nat) :
    pickRoutes p (xs ++ ys) = pickRoutes p xs ++ pickRoutes p ys := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases hp : p x <;> simp [pickRoutes, hp, ih]

theorem cross_pick_false (ss : List Scenario) (rs : List Nat)
    (h : crossFree ss rs = true) (s : Scenario) (hs : s ∈ ss)
    (p : Nat → Bool) : coveredBy survives s (pickRoutes p rs) = false := by
  have hr := allRows_sound (fun q => allRows (fun r => !survives r q) rs)
    ss h s hs
  cases hv : coveredBy survives s (pickRoutes p rs) with
  | false => rfl
  | true =>
    obtain ⟨r, hm, hl⟩ := (covered_iff s (pickRoutes p rs)).mp hv
    have hn := allRows_sound (fun r => !survives r s) rs hr r (pick_mem p rs r hm)
    simp [hl] at hn

theorem score_merge (a b : Model) (p : Nat → Bool)
    (ha : crossFree a.scenarios b.routes = true)
    (hb : crossFree b.scenarios a.routes = true) :
    score (merge a b) (pickRoutes p (merge a b).routes) =
      score a (pickRoutes p a.routes) + score b (pickRoutes p b.routes) := by
  change score (merge a b) (pickRoutes p (a.routes ++ b.routes)) = _
  rw [pick_append']
  unfold score
  change total (fun s => if coveredBy survives s
      (pickRoutes p a.routes ++ pickRoutes p b.routes) then s.weight else 0)
      (a.scenarios ++ b.scenarios) = _
  rw [total_append']
  have hl : total (fun s => if coveredBy survives s
      (pickRoutes p a.routes ++ pickRoutes p b.routes) then s.weight else 0)
      a.scenarios =
      total (fun s => if coveredBy survives s (pickRoutes p a.routes)
        then s.weight else 0) a.scenarios := by
    apply total_congr'
    intro s hs
    rw [covered_append, cross_pick_false a.scenarios b.routes ha s hs p]
    simp
  have hr : total (fun s => if coveredBy survives s
      (pickRoutes p a.routes ++ pickRoutes p b.routes) then s.weight else 0)
      b.scenarios =
      total (fun s => if coveredBy survives s (pickRoutes p b.routes)
        then s.weight else 0) b.scenarios := by
    apply total_congr'
    intro s hs
    rw [covered_append, cross_pick_false b.scenarios a.routes hb s hs p]
    simp
  rw [hl, hr]

theorem local_sound (b : Block) (k a : Nat) (p : Nat → Bool)
    (h : localCheck k b = true) (ha : a ≤ k)
    (hp : (pickRoutes p b.model.routes).length ≤ a) :
    score b.model (pickRoutes p b.model.routes) ≤ localUpper b a := by
  have hh : b.entries.length = k + 1 ∧
      allRows (fun n => treeCheck b.model n (localUpper b n) []
        b.model.routes (entryAt b.entries n).tree) (List.range (k + 1)) = true := by
    simpa [localCheck] using h
  have hm : a ∈ List.range (k + 1) := List.mem_range.mpr (by omega)
  have ht := allRows_sound _ _ hh.2 a hm
  have hlen : ([] : List Nat).length + (pickRoutes p b.model.routes).length ≤ a := by
    simpa using hp
  simpa using tree_sound b.model a (localUpper b a) p
    (entryAt b.entries a).tree [] b.model.routes ht hlen

theorem blocks_sound (bs : List Block) (k capacity : Nat) (p : Nat → Bool)
    (h : blocksCheck k bs = true) (hc : capacity ≤ k)
    (hp : (pickRoutes p (combined bs).routes).length ≤ capacity) :
    score (combined bs) (pickRoutes p (combined bs).routes) ≤ upperBound bs capacity := by
  induction bs generalizing capacity with
  | nil => simp [combined, score, total, upperBound]
  | cons b bs ih =>
    have hh : localCheck k b = true ∧
        (crossFree b.model.scenarios (combined bs).routes = true ∧
         (crossFree (combined bs).scenarios b.model.routes = true ∧
          blocksCheck k bs = true)) := by
      simpa [blocksCheck] using h
    let i := (pickRoutes p b.model.routes).length
    have hlen : i + (pickRoutes p (combined bs).routes).length ≤ capacity := by
      simpa [combined, merge, pick_append', i] using hp
    have hi : i ≤ capacity := by omega
    have hik : i ≤ k := by omega
    have ht : (pickRoutes p (combined bs).routes).length ≤ capacity - i := by omega
    have htk : capacity - i ≤ k := by omega
    have hl := local_sound b k i p hh.1 hik (Nat.le_refl _)
    have hr := ih (capacity - i) hh.2.2.2 htk ht
    change score (merge b.model (combined bs))
      (pickRoutes p (merge b.model (combined bs)).routes) ≤
      splitMax (localUpper b) (upperBound bs) capacity capacity
    rw [score_merge b.model (combined bs) p hh.2.1 hh.2.2.1]
    exact Nat.le_trans (Nat.add_le_add hl hr)
      (splitMax_bounds (localUpper b) (upperBound bs) capacity capacity i hi)

def checkGlobalComponents (bs : List Block) (k lower upper : Nat)
    (selected : List Nat) : Bool :=
  let m := combined bs
  let witness := pickRoutes (fun r => selected.contains r) m.routes
  blocksCheck k bs &&
    (decide (witness.length ≤ k) &&
     (decide (score m witness = lower) &&
      decide (upper = upperBound bs k)))

theorem global_components_sound (bs : List Block) (k lower upper : Nat)
    (selected : List Nat)
    (h : checkGlobalComponents bs k lower upper selected = true) :
    (∃ p : Nat → Bool, (pickRoutes p (combined bs).routes).length ≤ k ∧
      score (combined bs) (pickRoutes p (combined bs).routes) = lower) ∧
    (∀ p : Nat → Bool, (pickRoutes p (combined bs).routes).length ≤ k →
      score (combined bs) (pickRoutes p (combined bs).routes) ≤ upper) := by
  have hh : blocksCheck k bs = true ∧
      ((pickRoutes (fun r => selected.contains r) (combined bs).routes).length ≤ k ∧
       (score (combined bs) (pickRoutes (fun r => selected.contains r)
          (combined bs).routes) = lower ∧ upper = upperBound bs k)) := by
    simpa [checkGlobalComponents] using h
  refine ⟨⟨fun r => selected.contains r, hh.2.1, hh.2.2.1⟩, ?_⟩
  intro p hp
  rw [hh.2.2.2]
  exact blocks_sound bs k k p hh.1 (Nat.le_refl k) hp

#print axioms score_merge
#print axioms blocks_sound
#print axioms global_components_sound
end PortfolioComponentCertificate
