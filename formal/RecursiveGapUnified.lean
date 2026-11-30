import RecursiveGapGraphTranslation

/- Compose the verified abstract translations with executable rounds.
   Exact table correspondence is an explicit hypothesis, not a claim
   about arbitrary Python inputs or the implementation of the encoder. -/
namespace RecursiveGapUnified

open RecursiveGapPlanning RecursiveGapGraphTranslation

theorem grounded_congr {α : Type} (seed1 seed2 : α → Prop)
    (rule1 rule2 : List α → α → Prop)
    (hs : ∀ a, seed1 a ↔ seed2 a)
    (hr : ∀ ps a, rule1 ps a ↔ rule2 ps a)
    (n : Nat) (a : α) :
    Grounded seed1 rule1 n a ↔ Grounded seed2 rule2 n a := by
  induction n generalizing a with
  | zero => exact hs a
  | succ n ih =>
    constructor
    · intro h
      rcases h with h | ⟨ps, hps, hp⟩
      · exact Or.inl ((ih a).mp h)
      · exact Or.inr ⟨ps, (hr ps a).mp hps, fun p hm => (ih p).mp (hp p hm)⟩
    · intro h
      rcases h with h | ⟨ps, hps, hp⟩
      · exact Or.inl ((ih a).mpr h)
      · exact Or.inr ⟨ps, (hr ps a).mpr hps, fun p hm => (ih p).mpr (hp p hm)⟩

theorem joinExec_antichain (f g : ExecFamily) :
    IsAntichain (Decode (joinExec f g)) := by
  apply pruneInto_antichain
  intro p q hp
  obtain ⟨xs, hm, _⟩ := hp
  simp at hm

theorem premiseExec_antichain (f : Nat → ExecFamily) (ps : List Nat) :
    IsAntichain (Decode (premiseExec f ps)) := by
  cases ps with
  | nil =>
    intro p q hp hq _
    obtain ⟨xs, hx, heq⟩ := hp
    obtain ⟨ys, hy, heq'⟩ := hq
    change xs ∈ ([[]] : ExecFamily) at hx
    change ys ∈ ([[]] : ExecFamily) at hy
    have hxs : xs = [] := by simpa using hx
    have hys : ys = [] := by simpa using hy
    subst xs
    subst ys
    subst p
    subst q
    exact fun _ h => h
  | cons p ps =>
    exact joinExec_antichain (f p) (premiseExec f ps)

theorem alternativesExec_antichain (f : Nat → ExecFamily) (rs : List (List Nat)) :
    IsAntichain (Decode (alternativesExec f rs)) := by
  cases rs with
  | nil =>
    intro p q hp
    obtain ⟨xs, hm, _⟩ := hp
    change xs ∈ ([] : ExecFamily) at hm
    simp at hm
  | cons ps rs =>
    exact pruneInto_antichain _ _ (premiseExec_antichain f ps)

theorem execRound_antichain (init : Nat → ExecFamily)
    (routes : Nat → List (List Nat)) (hinit : ∀ a, IsAntichain (Decode (init a)))
    (n a : Nat) : IsAntichain (Decode (execRound init routes n a)) := by
  cases n with
  | zero => exact hinit a
  | succ n =>
    exact pruneInto_antichain _ _
      (alternativesExec_antichain (execRound init routes n) (routes a))

/- A target-preserving composition of restriction, injective renaming,
   premise deduplication and executable round computation. -/
theorem translated_round_closure {α : Type} (keep seed : α → Prop)
    (rule : List α → α → Prop) (encode : α → Nat)
    (inj : ∀ a b, encode a = encode b → a = b)
    (heads : List α)
    (backward : ∀ ps a, keep a → rule ps a → ∀ p ∈ ps, keep p)
    (all_heads : ∀ ps a, keep a → rule ps a → a ∈ heads)
    (init : Nat → ExecFamily) (routes : Nat → List (List Nat))
    (s : Nat → Prop)
    (seed_exact : ∀ b, Covers (Decode (init b)) s ↔
      ImageSeed encode (RestrictSeed keep seed) b)
    (rule_exact : ∀ qs b, qs ∈ routes b ↔
      DedupRule (ImageRule encode (RestrictRule keep rule)) qs b)
    (a : α) (ha : keep a) :
    Covers (Decode (execRound init routes heads.length (encode a))) s ↔
      Closure seed rule a := by
  exact (execRound_covers init routes s heads.length (encode a)).trans
    ((grounded_congr _ _ _ _ seed_exact rule_exact heads.length (encode a)).trans
    ((grounded_dedup (ImageSeed encode (RestrictSeed keep seed))
        (ImageRule encode (RestrictRule keep rule)) heads.length (encode a)).trans
    ((grounded_rename encode inj (RestrictSeed keep seed)
        (RestrictRule keep rule) heads.length a).trans
    ((grounded_restrict keep seed rule backward heads.length a ha).trans
      (reachable_head_bound keep seed rule heads backward all_heads a ha).symm))))

theorem translated_round_decides {α : Type} (keep seed : α → Prop)
    (rule : List α → α → Prop) (encode : α → Nat)
    (inj : ∀ a b, encode a = encode b → a = b)
    (heads : List α)
    (backward : ∀ ps a, keep a → rule ps a → ∀ p ∈ ps, keep p)
    (all_heads : ∀ ps a, keep a → rule ps a → a ∈ heads)
    (init : Nat → ExecFamily) (routes : Nat → List (List Nat))
    (s : LeafList)
    (seed_exact : ∀ b, Covers (Decode (init b)) (LeafSet s) ↔
      ImageSeed encode (RestrictSeed keep seed) b)
    (rule_exact : ∀ qs b, qs ∈ routes b ↔
      DedupRule (ImageRule encode (RestrictRule keep rule)) qs b)
    (a : α) (ha : keep a) :
    coveredB (execRound init routes heads.length (encode a)) s = true ↔
      Closure seed rule a := by
  exact (coveredB_spec _ s).trans
    (translated_round_closure keep seed rule encode inj heads backward all_heads
      init routes (LeafSet s) seed_exact rule_exact a ha)

end RecursiveGapUnified

#print axioms RecursiveGapUnified.grounded_congr
#print axioms RecursiveGapUnified.joinExec_antichain
#print axioms RecursiveGapUnified.premiseExec_antichain
#print axioms RecursiveGapUnified.alternativesExec_antichain
#print axioms RecursiveGapUnified.execRound_antichain
#print axioms RecursiveGapUnified.translated_round_closure
#print axioms RecursiveGapUnified.translated_round_decides
