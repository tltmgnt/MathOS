import PortfolioExecutableCertificate

namespace PortfolioComposableCertificates
open PortfolioExecutableCertificate

/- Composition concerns exactly one model and one capacity. The lower
   endpoint is attained by one feasible witness; every competitor is
   bounded by both checked upper endpoints. -/
theorem pair_check_sound (m : Model) (k : Nat) (a b : Certificate)
    (ha : check m k a = true) (hb : check m k b = true) :
    (∃ rs, Feasible m k rs ∧ score m rs = max a.lower b.lower) ∧
    (∀ rs, Feasible m k rs → score m rs ≤ min a.upper b.upper) := by
  obtain ⟨hfa, hla, hua⟩ := check_sound m k a ha
  obtain ⟨hfb, hlb, hub⟩ := check_sound m k b hb
  constructor
  · by_cases h : a.lower ≤ b.lower
    · exact ⟨b.selected, hfb, by rw [max_eq_right h, ← hlb]⟩
    · have h' : b.lower ≤ a.lower := by omega
      exact ⟨a.selected, hfa, by rw [max_eq_left h', ← hla]⟩
  · intro rs hf
    exact Nat.le_min.mpr ⟨hua rs hf, hub rs hf⟩

#print axioms pair_check_sound
end PortfolioComposableCertificates
