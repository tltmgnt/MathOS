import Mathlib

/-! Abstract conservation transfer. Concrete sparse-polynomial decoding
and its relation to these functions are not formally refined here. -/
namespace MathOS.InvariantTransport

universe u v w
variable {X : Type u} {Y : Type v} {Z : Type w}

/-- A conserved observable pulls back along an intertwining map. -/
theorem pullback (F : X → X) (G : Y → Y) (H : X → Y) (P : Y → Z)
    (bridge : ∀ x, H (F x) = G (H x))
    (conserved : ∀ y, P (G y) = P y) :
    ∀ x, P (H (F x)) = P (H x) := by
  intro x
  rw [bridge x, conserved (H x)]

/-- Intertwining maps compose, so a checked bridge can be reused. -/
theorem bridge_compose {W : Type*} (F : X → X) (G : Y → Y) (K : W → W)
    (H : X → Y) (J : Y → W)
    (h : ∀ x, H (F x) = G (H x))
    (j : ∀ y, J (G y) = K (J y)) :
    ∀ x, J (H (F x)) = K (J (H x)) := by
  intro x
  rw [h x, j (H x)]

end MathOS.InvariantTransport
