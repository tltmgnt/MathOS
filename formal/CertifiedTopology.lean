import Mathlib

namespace MathOS.CertifiedTopology

/-- Composition of certified continuous maps. -/
theorem compose_continuous {X Y Z : Type*}
    [TopologicalSpace X] [TopologicalSpace Y] [TopologicalSpace Z]
    {f : X → Y} {g : Y → Z} (hf : Continuous f) (hg : Continuous g) :
    Continuous (g ∘ f) := hg.comp hf

/-- Compactness transfers along a continuous map, not an arbitrary map. -/
theorem compact_image {X Y : Type*}
    [TopologicalSpace X] [TopologicalSpace Y]
    {s : Set X} {f : X → Y} (hs : IsCompact s) (hf : Continuous f) :
    IsCompact (f '' s) := hs.image hf

/-- Filter convergence composes under the explicitly specified filters.
    In particular this does not assert that weak convergence is strong. -/
theorem compose_tendsto {X Y Z : Type*}
    {lX : Filter X} {lY : Filter Y} {lZ : Filter Z}
    {f : X → Y} {g : Y → Z}
    (hf : Filter.Tendsto f lX lY) (hg : Filter.Tendsto g lY lZ) :
    Filter.Tendsto (g ∘ f) lX lZ := hg.comp hf

/-- Pull back an open set under a continuous map. -/
theorem open_preimage {X Y : Type*}
    [TopologicalSpace X] [TopologicalSpace Y]
    {s : Set Y} {f : X → Y} (hf : Continuous f) (hs : IsOpen s) :
    IsOpen (f ⁻¹' s) := hs.preimage hf

end MathOS.CertifiedTopology

#print axioms MathOS.CertifiedTopology.compose_continuous
#print axioms MathOS.CertifiedTopology.compact_image
#print axioms MathOS.CertifiedTopology.compose_tendsto
#print axioms MathOS.CertifiedTopology.open_preimage
