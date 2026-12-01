import Mathlib

/-! Sparse evaluation and well-founded reduction contracts.

The concrete Python rank encoding is separately checked at runtime. These
lemmas establish the abstract termination principle and list evaluation
semantics; they do not refine the Python representation automatically.
-/

open scoped BigOperators

namespace MathOS.OperatorTermination

abbrev Sparse (ι : Type*) := List ((ι → ℕ) × ℚ)

def monomial {ι : Type*} [Fintype ι] (m : ι → ℕ) (x : ι → ℚ) : ℚ :=
  ∏ i, x i ^ m i

def evaluate {ι : Type*} [Fintype ι] (p : Sparse ι) (x : ι → ℚ) : ℚ :=
  (p.map (fun t => t.2 * monomial t.1 x)).sum

theorem evaluate_append {ι : Type*} [Fintype ι]
    (p q : Sparse ι) (x : ι → ℚ) :
    evaluate (p ++ q) x = evaluate p x + evaluate q x := by
  simp [evaluate, List.sum_append]

theorem evaluate_single {ι : Type*} [Fintype ι]
    (m : ι → ℕ) (c : ℚ) (x : ι → ℚ) :
    evaluate [(m,c)] x = c * monomial m x := by
  simp [evaluate]

/-- Every finite strictly decreasing natural-rank trace has bounded length. -/
def Descending (rank : σ → ℕ) : σ → List σ → Prop
  | _, [] => True
  | a, b :: bs => rank b < rank a ∧ Descending rank b bs

theorem trace_length_le_rank {σ : Type*} (rank : σ → ℕ)
    (a : σ) (states : List σ) (h : Descending rank a states) :
    states.length ≤ rank a := by
  induction states generalizing a with
  | nil => simp
  | cons b bs ih =>
      change rank b < rank a ∧ Descending rank b bs at h
      have hb := ih b h.2
      simp only [List.length_cons]
      omega

/-- A total transition with strict rank descent reaches a terminal state.
The terminal predicate and step-decrease theorem are explicit hypotheses. -/
theorem reaches_terminal {σ : Type*} (rank : σ → ℕ)
    (terminal : σ → Prop) (step : σ → σ)
    (decreases : ∀ s, ¬ terminal s → rank (step s) < rank s)
    (s : σ) : ∃ n : ℕ, terminal ((step^[n]) s) := by
  classical
  have aux : ∀ k : ℕ, ∀ s : σ, rank s = k →
      ∃ n : ℕ, terminal ((step^[n]) s) := by
    intro k
    induction k using Nat.strong_induction_on with
    | h k ih =>
        intro s hs
        by_cases ht : terminal s
        · exact ⟨0, ht⟩
        · have hd : rank (step s) < k := by
            rw [← hs]
            exact decreases s ht
          obtain ⟨n, hn⟩ := ih (rank (step s)) hd (step s) rfl
          exact ⟨n+1, by simpa only [Function.iterate_succ_apply] using hn⟩
  exact aux (rank s) s rfl

#print axioms evaluate_append
#print axioms evaluate_single
#print axioms trace_length_le_rank
#print axioms reaches_terminal

end MathOS.OperatorTermination
