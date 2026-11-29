import Mathlib

open Filter Set

namespace MathOS.InfiniteTopologyTransport

/-- Product convergence for an arbitrary filter, not only a sequence. -/
theorem product_convergence {I A : Type*} {X : I → Type*}
    [∀ i, TopologicalSpace (X i)] {l : Filter A}
    {u : A → ∀ i, X i} {x : ∀ i, X i} :
    Tendsto u l (nhds x) ↔ ∀ i, Tendsto (fun a => u a i) l (nhds (x i)) :=
  tendsto_pi_nhds

/-- Tychonoff's theorem for arbitrary real interval products. -/
theorem compact_cube {I : Type*} (B : ℝ) :
    IsCompact (Set.pi (Set.univ : Set I) (fun _ => Set.Icc (-B) B)) :=
  isCompact_univ_pi (fun _ => isCompact_Icc)

/-- Actual weak-star topology on a continuous dual, not the norm topology. -/
theorem weakstar_closed_ball {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (c : NormedSpace.Dual ℝ E) (r : ℝ) :
    IsCompact (WeakDual.toNormedDual ⁻¹' Metric.closedBall c r) :=
  WeakDual.isCompact_closedBall ℝ c r

/-- Filter convergence in the actual weak-star topology is equivalent to
    convergence against every evaluation test, without a norm-topology assumption. -/
theorem weakstar_filter_convergence {E A : Type*}
    [NormedAddCommGroup E] [NormedSpace ℝ E]
    {l : Filter A} {f : A → WeakDual ℝ E} {x : WeakDual ℝ E} :
    Tendsto f l (nhds x) ↔
      ∀ y, Tendsto (fun i => topDualPairing ℝ E (f i) y) l
        (nhds (topDualPairing ℝ E x y)) :=
  _root_.tendsto_iff_forall_eval_tendsto_topDualPairing

/-- A first-countable compact set supports subsequence extraction. -/
theorem compact_subsequence {X : Type*} [TopologicalSpace X] [FirstCountableTopology X]
    {s : Set X} {u : ℕ → X} (hs : IsCompact s) (hu : ∀ n, u n ∈ s) :
    ∃ a ∈ s, ∃ φ : ℕ → ℕ, StrictMono φ ∧ Tendsto (u ∘ φ) atTop (nhds a) :=
  hs.tendsto_subseq hu

/-- Composing homotopies of actual continuous maps. -/
theorem homotopy_composition {X Y Z : Type*}
    [TopologicalSpace X] [TopologicalSpace Y] [TopologicalSpace Z]
    {f g : ContinuousMap X Y} {p q : ContinuousMap Y Z}
    (h : ContinuousMap.Homotopic f g) (k : ContinuousMap.Homotopic p q) :
    ContinuousMap.Homotopic (p.comp f) (q.comp g) :=
  h.hcomp k

/-- Commuting cochain squares carry cocycles to cocycles. -/
theorem transport_cocycle {V W V' W' : Type*}
    [AddCommGroup V] [Module ℚ V] [AddCommGroup W] [Module ℚ W]
    [AddCommGroup V'] [Module ℚ V'] [AddCommGroup W'] [Module ℚ W']
    (d : V →ₗ[ℚ] W) (d' : V' →ₗ[ℚ] W')
    (f : V →ₗ[ℚ] V') (g : W →ₗ[ℚ] W')
    (h : ∀ x, d' (f x) = g (d x)) {x : V} (hx : d x = 0) :
    d' (f x) = 0 := by
  rw [h, hx, map_zero]

/-- Commuting squares carry explicit coboundary witnesses to witnesses. -/
theorem transport_boundary {U V U' V' : Type*}
    [AddCommGroup U] [Module ℚ U] [AddCommGroup V] [Module ℚ V]
    [AddCommGroup U'] [Module ℚ U'] [AddCommGroup V'] [Module ℚ V']
    (d : U →ₗ[ℚ] V) (d' : U' →ₗ[ℚ] V')
    (f : U →ₗ[ℚ] U') (g : V →ₗ[ℚ] V')
    (h : ∀ x, g (d x) = d' (f x)) {v : V} {u : U} (hv : v = d u) :
    g v = d' (f u) := by
  rw [hv, h]

/-- The cochain homotopy identity on a cocycle gives a coboundary difference.
    This is the abstract algebraic implication of a checked prism identity,
    not a formalization of the simplicial prism construction. -/
theorem homotopy_difference_boundary {V W U V' : Type*}
    [AddCommGroup V] [Module ℚ V] [AddCommGroup W] [Module ℚ W]
    [AddCommGroup U] [Module ℚ U] [AddCommGroup V'] [Module ℚ V']
    (d : V →ₗ[ℚ] W) (d' : U →ₗ[ℚ] V')
    (f g : V →ₗ[ℚ] V') (p : V →ₗ[ℚ] U) (q : W →ₗ[ℚ] V')
    (h : ∀ x, g x - f x = d' (p x) + q (d x)) {x : V} (hx : d x = 0) :
    g x - f x = d' (p x) := by
  rw [h, hx, map_zero, add_zero]

end MathOS.InfiniteTopologyTransport

#print axioms MathOS.InfiniteTopologyTransport.product_convergence
#print axioms MathOS.InfiniteTopologyTransport.compact_cube
#print axioms MathOS.InfiniteTopologyTransport.weakstar_closed_ball
#print axioms MathOS.InfiniteTopologyTransport.weakstar_filter_convergence
#print axioms MathOS.InfiniteTopologyTransport.compact_subsequence
#print axioms MathOS.InfiniteTopologyTransport.homotopy_composition
#print axioms MathOS.InfiniteTopologyTransport.transport_cocycle
#print axioms MathOS.InfiniteTopologyTransport.transport_boundary
#print axioms MathOS.InfiniteTopologyTransport.homotopy_difference_boundary
