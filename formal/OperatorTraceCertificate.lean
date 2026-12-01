import Mathlib

/-! Rank digits and compositional conservation for concrete certificates.

These are arithmetic lemmas used by the certificate design. They do
not identify the Python representation with the Lean data structures.
-/

namespace MathOS.OperatorTraceCertificate

/-- Appending a bounded digit preserves a strict prefix comparison. -/
theorem append_digit_lt {base a b i j : ℕ}
    (hab : a < b) (hi : i < base) :
    a * base + i < b * base + j := by
  calc
    a * base + i < a * base + base := Nat.add_lt_add_left hi _
    _ = (a + 1) * base := by ring
    _ ≤ b * base := Nat.mul_le_mul_right base (by omega)
    _ ≤ b * base + j := by omega

/-- Equal prefixes compare by their final digits. -/
theorem append_digit_same_prefix (base a : ℕ) {i j : ℕ}
    (h : i < j) : a * base + i < a * base + j :=
  Nat.add_lt_add_left h _

/-- Iterating digit appends preserves strict comparison of prefixes when
each appended digit of the smaller number is within the radix. -/
def appendDigits (base : ℕ) : ℕ → List ℕ → ℕ
  | a, [] => a
  | a, i :: is => appendDigits base (a * base + i) is

theorem append_digits_lt (base : ℕ) (xs ys : List ℕ)
    (lengths : xs.length = ys.length)
    (bounded : ∀ i ∈ xs, i < base) (a b : ℕ) (hab : a < b) :
    appendDigits base a xs < appendDigits base b ys := by
  induction xs generalizing ys a b with
  | nil =>
      cases ys with
      | nil => exact hab
      | cons j js => simp at lengths
  | cons i is ih =>
      cases ys with
      | nil => simp at lengths
      | cons j js =>
          have hlen : is.length = js.length := by simpa using lengths
          have hi : i < base := bounded i (by simp)
          have htail : ∀ k ∈ is, k < base := by
            intro k hk
            exact bounded k (by simp [hk])
          change appendDigits base (a * base + i) is <
            appendDigits base (b * base + j) js
          exact ih js hlen htail _ _ (append_digit_lt hab hi)

/-- A sequence of evaluated states with equal adjacent values has
unchanged evaluation at every position. -/
def Conserved {S V : Type*} (evaluate : S → V) : S → List S → Prop
  | _, [] => True
  | a, b :: bs => evaluate a = evaluate b ∧ Conserved evaluate b bs

theorem conserved_evaluation {S V : Type*} (evaluate : S → V)
    (a : S) (xs : List S) (h : Conserved evaluate a xs) :
    ∀ b ∈ xs, evaluate b = evaluate a := by
  induction xs generalizing a with
  | nil => simp
  | cons b bs ih =>
      change evaluate a = evaluate b ∧ Conserved evaluate b bs at h
      intro c hc
      rcases List.mem_cons.mp hc with hc | hc
      · subst c
        exact h.1.symm
      · exact (ih b h.2 c hc).trans h.1.symm

#print axioms append_digit_lt
#print axioms append_digit_same_prefix
#print axioms append_digits_lt
#print axioms conserved_evaluation

end MathOS.OperatorTraceCertificate
