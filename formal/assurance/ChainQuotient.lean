import Mathlib

/- Candidate refinement of the #507 chain equations. No pinned replay has
   been performed for this new file. This is a quotient of cycle vectors as
   a type equivalence; the bundled linear isomorphism and finrank are open. -/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance.ChainQuotient

abbrev Mat (n k : Nat) := Matrix (Fin n) (Fin k) (ZMod 2)

section
variable {m n p k : Nat}
variable (A : Mat m n) (D : Mat n p) (E F G : Mat n n)
variable (U : Mat p n) (S : Mat n m)

theorem split_cycle (hs : E + F + G = 1) (he : E = D * U)
    (hg : G = S * A) (x : Mat n k) (hx : A * x = 0) :
    x = D * (U * x) + F * x := by
  have hz : G * x = 0 := by
    rw [hg, Matrix.mul_assoc, hx, Matrix.mul_zero]
  calc
    x = (1 : Mat n n) * x := by simp
    _ = (E + F + G) * x := by rw [hs]
    _ = E * x + F * x := by rw [Matrix.add_mul, Matrix.add_mul, hz, add_zero]
    _ = D * (U * x) + F * x := by rw [he, Matrix.mul_assoc]

theorem cycle_fiber (hs : E + F + G = 1) (he : E = D * U)
    (hg : G = S * A) (hfd : F * D = 0) (x y : Mat n k)
    (hx : A * x = 0) (hy : A * y = 0) :
    F * x = F * y ↔ ∃ z : Mat p k, x = y + D * z := by
  constructor
  · intro h
    refine ⟨U * x - U * y, ?_⟩
    have dx := split_cycle A D E F G U S hs he hg x hx
    have dy := split_cycle A D E F G U S hs he hg y hy
    calc
      x = D * (U * x) + F * x := dx
      _ = D * (U * x) + F * y := by rw [h]
      _ = (D * (U * y) + F * y) + D * (U * x - U * y) := by
        rw [Matrix.mul_sub]
        abel
      _ = y + D * (U * x - U * y) := by rw [← dy]
  · rintro ⟨z, hz⟩
    rw [hz, Matrix.mul_add, ← Matrix.mul_assoc F D z, hfd, Matrix.zero_mul, add_zero]

theorem fixed_on_cycles (hs : E + F + G = 1) (he : E = D * U)
    (hg : G = S * A) (hfd : F * D = 0) (x : Mat n k)
    (hx : A * x = 0) : F * (F * x) = F * x := by
  have h := congrArg (fun z => F * z) (split_cycle A D E F G U S hs he hg x hx)
  rw [Matrix.mul_add, ← Matrix.mul_assoc F D (U * x), hfd, Matrix.zero_mul, zero_add] at h
  exact h.symm

end

abbrev Cycles {m n : Nat} (A : Mat m n) :=
    {x : Mat n 1 // A * x = 0}

def BoundaryRel {m n p : Nat} (A : Mat m n) (D : Mat n p)
    (x y : Cycles A) : Prop :=
    ∃ z : Mat p 1, x.val = y.val + D * z

abbrev FixedCycles {m n : Nat} (A : Mat m n) (F : Mat n n) :=
    {x : Mat n 1 // A * x = 0 ∧ F * x = x}

def quotientEquiv {m n p : Nat}
    (A : Mat m n) (D : Mat n p) (E F G : Mat n n)
    (U : Mat p n) (S : Mat n m)
    (hs : E + F + G = 1) (he : E = D * U)
    (hg : G = S * A) (hfd : F * D = 0) (haf : A * F = 0) :
    Quot (BoundaryRel A D) ≃ FixedCycles A F := by
  let representative : Cycles A → FixedCycles A F := fun x =>
    ⟨F * x.val, by
      constructor
      · rw [← Matrix.mul_assoc A F x.val, haf, Matrix.zero_mul]
      · exact fixed_on_cycles A D E F G U S hs he hg hfd x.val x.property⟩
  let forward : Quot (BoundaryRel A D) → FixedCycles A F :=
    Quot.lift representative (by
      intro x y h
      apply Subtype.ext
      exact (cycle_fiber A D E F G U S hs he hg hfd
        x.val y.val x.property y.property).2 h)
  let backward : FixedCycles A F → Quot (BoundaryRel A D) :=
    fun x => Quot.mk _ ⟨x.val, x.property.1⟩
  refine ⟨forward, backward, ?_, ?_⟩
  · intro q
    refine Quot.inductionOn q ?_
    intro x
    change Quot.mk (BoundaryRel A D) (⟨(representative x).val,
      (representative x).property.1⟩ : Cycles A) = Quot.mk _ x
    apply Quot.sound
    exact (cycle_fiber A D E F G U S hs he hg hfd (F * x.val) x.val
      (representative x).property.1 x.property).1 (representative x).property.2
  · intro x
    apply Subtype.ext
    change F * x.val = x.val
    exact x.property.2

-- All eight original core equations, but global idempotence fails.
theorem core_scope_counterexample :
    ∃ (A : Mat 1 2) (D : Mat 2 1) (E F G : Mat 2 2)
      (U : Mat 1 2) (S : Mat 2 1),
      A * D = 0 ∧ E + F + G = 1 ∧ E = D * U ∧ G = S * A ∧
      E * D = D ∧ F * D = 0 ∧ A * E = 0 ∧ A * F = 0 ∧ F * F ≠ F := by
  refine ⟨!![0, 1], !![1; 0], !![1, 1; 0, 0], !![0, 1; 0, 0],
    !![0, 0; 0, 1], !![1, 1], !![0; 1], ?_⟩
  decide

end MathOS.Assurance.ChainQuotient

#print axioms MathOS.Assurance.ChainQuotient.split_cycle
#print axioms MathOS.Assurance.ChainQuotient.cycle_fiber
#print axioms MathOS.Assurance.ChainQuotient.fixed_on_cycles
#print axioms MathOS.Assurance.ChainQuotient.quotientEquiv
#print axioms MathOS.Assurance.ChainQuotient.core_scope_counterexample
