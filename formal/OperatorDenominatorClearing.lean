import Mathlib

/-! Rational denominator clearing and signed natural halves.

These lemmas describe the mathematical bridge used by the executable
certificate translator. They do not identify its sparse representation
or prove that the generated halves satisfy the hypotheses.
-/

namespace MathOS.OperatorDenominatorClearing

theorem clear_scale_iff {d a b : ℚ} (hd : d ≠ 0) :
    d * a = d * b ↔ a = b := by
  constructor
  · intro h
    have hz : d * (a - b) = 0 := by
      rw [mul_sub, h, sub_self]
    rcases mul_eq_zero.mp hz with hz | hz
    · exact (hd hz).elim
    · exact sub_eq_zero.mp hz
  · intro h
    rw [h]

theorem signed_halves_iff (ap an bp bn : ℚ) :
    ap - an = bp - bn ↔ ap + bn = bp + an := by
  constructor <;> intro h <;> linarith

theorem cleared_nat_halves_iff {d a b : ℚ} {ap an bp bn : ℕ}
    (hd : d ≠ 0)
    (ha : d * a = (ap : ℚ) - (an : ℚ))
    (hb : d * b = (bp : ℚ) - (bn : ℚ)) :
    a = b ↔ ap + bn = bp + an := by
  calc
    a = b ↔ d * a = d * b := (clear_scale_iff hd).symm
    _ ↔ (ap : ℚ) - (an : ℚ) = (bp : ℚ) - (bn : ℚ) := by rw [ha, hb]
    _ ↔ (ap : ℚ) + (bn : ℚ) = (bp : ℚ) + (an : ℚ) :=
      signed_halves_iff _ _ _ _
    _ ↔ ap + bn = bp + an := by
      constructor
      · intro h
        exact_mod_cast h
      · intro h
        exact_mod_cast h

#print axioms clear_scale_iff
#print axioms signed_halves_iff
#print axioms cleared_nat_halves_iff

end MathOS.OperatorDenominatorClearing
