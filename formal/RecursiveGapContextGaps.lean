import RecursiveGapGraphTranslation

/- Local hypotheses are a hypothetical assignment of support leaves,
   never an unconditional theorem. Abstract semantics, not Python refinement. -/
namespace RecursiveGapContextGaps
open RecursiveGapPlanning RecursiveGapGraphTranslation

theorem coverage_mono {α : Type} (F : (α → Prop) → Prop)
    (s t : α → Prop) (h : Included s t) :
    Covers F s → Covers F t := by
  rintro ⟨p, hp, hps⟩
  exact ⟨p, hp, fun a ha => h a (hps a ha)⟩

theorem context_only_iff {α : Type} (H : α → Prop)
    (F : (α → Prop) → Prop) :
    Covers (ResidualFamily H F) (fun _ => False) ↔ Covers F H := by
  rw [covers_residual]
  constructor
  · intro h
    exact coverage_mono F _ H (fun _ ha => ha.elim False.elim id) h
  · intro h
    exact coverage_mono F H _ (fun _ ha => Or.inr ha) h

theorem context_residual_weaken {α : Type} (H K s : α → Prop)
    (F : (α → Prop) → Prop) (sub : Included H K) :
    Covers (ResidualFamily H F) s → Covers (ResidualFamily K F) s := by
  intro h
  apply (covers_residual K F s).mpr
  apply coverage_mono F (fun a => s a ∨ H a) (fun a => s a ∨ K a) _
    ((covers_residual H F s).mp h)
  intro a ha
  exact ha.elim Or.inl (fun hh => Or.inr (sub a hh))

theorem context_exec_residual (init : Nat → ExecFamily)
    (routes : Nat → List (List Nat)) (heads : List Nat)
    (all_heads : ∀ ps a, ps ∈ routes a → a ∈ heads)
    (H s : Nat → Prop) (a : Nat) :
    Covers (ResidualFamily H (Decode (execRound init routes heads.length a))) s ↔
      Closure (fun v => Covers (Decode (init v)) (fun x => s x ∨ H x))
        (fun ps v => ps ∈ routes v) a := by
  exact (covers_residual H _ s).trans
    ((execRound_covers init routes (fun x => s x ∨ H x) heads.length a).trans
      (rule_head_bound _ _ heads all_heads a).symm)

end RecursiveGapContextGaps

#print axioms RecursiveGapContextGaps.coverage_mono
#print axioms RecursiveGapContextGaps.context_only_iff
#print axioms RecursiveGapContextGaps.context_residual_weaken
#print axioms RecursiveGapContextGaps.context_exec_residual
