/- Abstract single-scenario coverage and diminishing marginal eligibility.
   This does not verify the Python optimizer. -/
namespace PortfolioScenarioCoverage

def Survives {R : Type} (support withdrawal : R → Prop) : Prop :=
  ∀ r, support r → ¬ withdrawal r

def Covers {P : Type} (selected survives : P → Prop) : Prop :=
  ∃ p, selected p ∧ survives p

theorem coverage_mono {P : Type} {small large survives : P → Prop}
    (h : ∀ p, small p → large p) :
    Covers small survives → Covers large survives := by
  intro hc
  obtain ⟨p, hs, hv⟩ := hc
  exact ⟨p, h p hs, hv⟩

theorem marginal_eligibility {P : Type} {small large survives : P → Prop}
    (h : ∀ p, small p → large p) (candidate : P) :
    (survives candidate ∧ ¬ Covers large survives) →
    (survives candidate ∧ ¬ Covers small survives) := by
  intro hc
  exact ⟨hc.1, fun hs => hc.2 (coverage_mono h hs)⟩

#print axioms coverage_mono
#print axioms marginal_eligibility
end PortfolioScenarioCoverage
