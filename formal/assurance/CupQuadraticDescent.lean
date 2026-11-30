import Mathlib

/- Abstract generator criterion behind finite mod-two square descent.
   B takes values in the additive quotient (coboundaries already killed).
   A generator list represents the sum of those generators selected by
   a binary mask. This candidate is not a formalization of cup-i itself. -/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance.CupDescent

variable {A C : Type} [AddCommMonoid A] [AddCommMonoid C]

theorem cross_sum (B : A → A → C)
    (zeroL : ∀ y, B 0 y = 0) (zeroR : ∀ x, B x 0 = 0)
    (addL : ∀ x y z, B (x + y) z = B x z + B y z)
    (addR : ∀ x y z, B x (y + z) = B x y + B x z)
    (a : A) (xs : List A)
    (h : ∀ x ∈ xs, B a x + B x a = 0) :
    B a xs.sum + B xs.sum a = 0 := by
  induction xs with
  | nil => simp [zeroL, zeroR]
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht := ih (fun y hy => h y (by simp [hy]))
    simp only [List.sum_cons, addL, addR]
    calc
      (B a x + B a xs.sum) + (B x a + B xs.sum a)
          = (B a x + B x a) + (B a xs.sum + B xs.sum a) := by ac_rfl
      _ = 0 := by rw [hx, ht, zero_add]

theorem diagonal_sum (B : A → A → C)
    (zeroL : ∀ y, B 0 y = 0) (zeroR : ∀ x, B x 0 = 0)
    (addL : ∀ x y z, B (x + y) z = B x z + B y z)
    (addR : ∀ x y z, B x (y + z) = B x y + B x z)
    (xs : List A)
    (h : ∀ x ∈ xs, ∀ y ∈ xs, B x y + B y x = 0) :
    B xs.sum xs.sum = (xs.map (fun x => B x x)).sum := by
  induction xs with
  | nil => simp [zeroL]
  | cons a xs ih =>
    have ht := ih (fun x hx y hy => h x (by simp [hx]) y (by simp [hy]))
    have hc := cross_sum B zeroL zeroR addL addR a xs
      (fun x hx => h a (by simp) x (by simp [hx]))
    simp only [List.sum_cons, List.map_cons, addL, addR]
    calc
      (B a a + B a xs.sum) + (B xs.sum a + B xs.sum xs.sum)
          = B a a + B xs.sum xs.sum + (B a xs.sum + B xs.sum a) := by ac_rfl
      _ = B a a + (xs.map (fun x => B x x)).sum := by rw [hc, add_zero, ht]

theorem boundary_invariance (B : A → A → C)
    (zeroL : ∀ y, B 0 y = 0) (zeroR : ∀ x, B x 0 = 0)
    (addL : ∀ x y z, B (x + y) z = B x z + B y z)
    (addR : ∀ x y z, B x (y + z) = B x y + B x z)
    (xs ys : List A)
    (h : ∀ x ∈ xs ++ ys, ∀ y ∈ xs ++ ys, B x y + B y x = 0)
    (hz : ∀ y ∈ ys, B y y = 0) :
    B (xs.sum + ys.sum) (xs.sum + ys.sum) = B xs.sum xs.sum := by
  have hzero : ∀ zs : List A, (∀ z ∈ zs, B z z = 0) →
      (zs.map (fun z => B z z)).sum = 0 := by
    intro zs
    induction zs with
    | nil => simp
    | cons z zs ih =>
      intro hh
      simp only [List.map_cons, List.sum_cons]
      rw [hh z (by simp), ih (fun q hq => hh q (by simp [hq])), zero_add]
  have hd := diagonal_sum B zeroL zeroR addL addR (xs ++ ys) h
  have hx := diagonal_sum B zeroL zeroR addL addR xs
    (fun x hx y hy => h x (List.mem_append_left ys hx) y (List.mem_append_left ys hy))
  rw [List.sum_append, List.map_append, List.sum_append, hzero ys hz, add_zero, ← hx] at hd
  exact hd

end MathOS.Assurance.CupDescent

#print axioms MathOS.Assurance.CupDescent.cross_sum
#print axioms MathOS.Assurance.CupDescent.diagonal_sum
#print axioms MathOS.Assurance.CupDescent.boundary_invariance
