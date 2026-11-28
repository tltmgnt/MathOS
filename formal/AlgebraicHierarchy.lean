import Mathlib

namespace MathOS.AlgebraicHierarchy

/-- Multiplicative homomorphisms preserve products. -/
theorem group_transport {G H : Type*} [Group G] [Group H]
    (f : G →* H) (a b : G) : f (a * b) = f a * f b :=
  map_mul f a b

/-- Ring homomorphisms preserve distributive expressions. -/
theorem ring_transport {R S : Type*} [Ring R] [Ring S]
    (f : R →+* S) (a b c : R) :
    f (a * (b + c)) = f a * (f b + f c) := by
  rw [map_mul, map_add]

/-- An injective map cannot collapse a counterexample equality. -/
theorem counterexample_transport {A B : Type*} (f : A → B)
    (hf : Function.Injective f) (a b : A) (h : a ≠ b) :
    f a ≠ f b := fun he => h (hf he)

/-- Surjectivity transports universally quantified unary predicates.
    Products of carrier equivalences give the multi-variable analogue. -/
theorem universal_transport {A B : Type*} (f : A → B)
    (hf : Function.Surjective f) (P : B → Prop)
    (h : ∀ a, P (f a)) : ∀ b, P b := by
  intro b
  obtain ⟨a, rfl⟩ := hf b
  exact h a

/-- Pairing two maps is the unique map with the specified projections. -/
theorem product_unique {X A B : Type*} (f : X → A) (g : X → B)
    (h : X → A × B) (hl : ∀ x, (h x).1 = f x)
    (hr : ∀ x, (h x).2 = g x) : h = fun x => (f x, g x) := by
  funext x
  exact Prod.ext (hl x) (hr x)

/-- The product of two multiplicative maps is multiplicative. -/
theorem product_preservation {X A B : Type*} [Monoid X] [Monoid A] [Monoid B]
    (f : X →* A) (g : X →* B) (x y : X) :
    (f (x*y), g (x*y)) = (f x, g x) * (f y, g y) := by
  change (f (x*y), g (x*y)) = (f x * f y, g x * g y)
  rw [map_mul, map_mul]

end MathOS.AlgebraicHierarchy

#print axioms MathOS.AlgebraicHierarchy.group_transport
#print axioms MathOS.AlgebraicHierarchy.ring_transport
#print axioms MathOS.AlgebraicHierarchy.counterexample_transport
#print axioms MathOS.AlgebraicHierarchy.universal_transport
#print axioms MathOS.AlgebraicHierarchy.product_unique
#print axioms MathOS.AlgebraicHierarchy.product_preservation
