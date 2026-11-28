import Init

namespace PnpGuardedPaths

inductive GuardedPath (g : Prop) : Prop → Prop → Prop where
  | refl (a : Prop) : GuardedPath g a a
  | step {a b c : Prop} :
      (g ∨ (a → b)) → GuardedPath g b c → GuardedPath g a c

theorem pathSound (g : Prop) {a b : Prop} (p : GuardedPath g a b) :
    g ∨ (a → b) := by
  induction p with
  | refl _ => exact Or.inr (fun h => h)
  | step edge _ ih =>
    cases edge with
    | inl hg => exact Or.inl hg
    | inr ab =>
      cases ih with
      | inl hg => exact Or.inl hg
      | inr bc => exact Or.inr (fun ha => bc (ab ha))

theorem guardedUnit (g p : Prop) (split : p ∨ ¬p)
    (forward : GuardedPath g p (¬p))
    (backward : GuardedPath g (¬p) p) : g := by
  cases pathSound g forward with
  | inl hg => exact hg
  | inr f =>
    cases pathSound g backward with
    | inl hg => exact hg
    | inr b =>
      cases split with
      | inl hp => exact False.elim (f hp hp)
      | inr hn => exact False.elim (hn (b hn))

theorem guardedRefutation (g : Prop) (positive : g) (negative : ¬g) : False :=
  negative positive

#print axioms PnpGuardedPaths.pathSound
#print axioms PnpGuardedPaths.guardedUnit
#print axioms PnpGuardedPaths.guardedRefutation

end PnpGuardedPaths
