# MATH-510 — Independent mathematical research capstone

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** agentic-clay, math-508, math-509 (see [catalog](../catalog.json)).  
**Outcome:** Deliver a reproducible scoped mathematical result or unresolved research dossier for independent critique.

Read the [implementation and mathematical scope](../../../docs/portfolio/RESEARCH_ACCELERATION.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_research_acceleration.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Proposal and literature | Select one of the existing seven tracks, identify the precise source target and one small missing bridge; record literature and assumptions. | Scope, source ledger and research question |
| 2 | Proof and falsification | Develop a proof candidate and counterexample search with exact goals; retain failed attempts. | Notebook, candidate, negative controls and unresolved assumptions |
| 3 | Reproducibility and transfer | Freeze a commit, inputs, commands and kernel evidence; have another operator reproduce a small result and test a transfer condition. | Manifest, reproduction report and comparison |
| 4 | Independent critique | Obtain an actual independent subject expert's critique, revise the dossier, and explicitly retain any unresolved objections. | External critique reference, revision log and final scoped handoff |

## Practical examination

Defend the final dossier before an independent subject expert. Demonstrate one reproducible verified result or a well-documented unresolved attempt; explain all assumptions, counterexamples, novelty limits and remaining work. No prize or accreditation claim.

The exam requires a separate, genuinely independent subject-matter reviewer; a recorded reference is not authenticated by the planner.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
