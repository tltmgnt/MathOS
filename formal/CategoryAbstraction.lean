import Mathlib

open CategoryTheory
open CategoryTheory.Limits

namespace MathOS.CategoryAbstraction

theorem composition_associative {C : Type*} [Category C]
    {W X Y Z : C} (f : W ⟶ X) (g : X ⟶ Y) (h : Y ⟶ Z) :
    (f ≫ g) ≫ h = f ≫ (g ≫ h) :=
  Category.assoc f g h

theorem functor_composition {C D : Type*} [Category C] [Category D]
    (F : C ⥤ D) {X Y Z : C} (f : X ⟶ Y) (g : Y ⟶ Z) :
    F.map (f ≫ g) = F.map f ≫ F.map g :=
  F.map_comp f g

theorem natural_square {C D : Type*} [Category C] [Category D]
    {F G : C ⥤ D} (a : F ⟶ G) {X Y : C} (f : X ⟶ Y) :
    F.map f ≫ a.app Y = a.app X ≫ G.map f :=
  a.naturality f

theorem limit_factorization {J C : Type*} [Category J] [Category C]
    {F : J ⥤ C} {t : Cone F} (h : IsLimit t) (s : Cone F) (j : J) :
    h.lift s ≫ t.π.app j = s.π.app j :=
  h.fac s j

theorem limit_mediator_unique {J C : Type*} [Category J] [Category C]
    {F : J ⥤ C} {t : Cone F} (h : IsLimit t) (s : Cone F)
    (m : s.pt ⟶ t.pt) (hm : ∀ j, m ≫ t.π.app j = s.π.app j) :
    m = h.lift s :=
  h.uniq s m hm

theorem colimit_mediator_unique {J C : Type*} [Category J] [Category C]
    {F : J ⥤ C} {t : Cocone F} (h : IsColimit t) (s : Cocone F)
    (m : t.pt ⟶ s.pt) (hm : ∀ j, t.ι.app j ≫ m = s.ι.app j) :
    m = h.desc s :=
  h.uniq s m hm

end MathOS.CategoryAbstraction

#print axioms MathOS.CategoryAbstraction.composition_associative
#print axioms MathOS.CategoryAbstraction.functor_composition
#print axioms MathOS.CategoryAbstraction.natural_square
#print axioms MathOS.CategoryAbstraction.limit_factorization
#print axioms MathOS.CategoryAbstraction.limit_mediator_unique
#print axioms MathOS.CategoryAbstraction.colimit_mediator_unique
