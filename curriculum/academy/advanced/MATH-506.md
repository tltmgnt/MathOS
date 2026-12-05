# MATH-506 — AI-assisted proof synthesis

**Duration:** 4 weeks, suggested 8–12 hours/week. **Prerequisites:** math-504 (see [catalog](../catalog.json)).  
**Outcome:** Evaluate structured proof proposals with exact goal binding, replay and benchmark provenance.

Read the [implementation and mathematical scope](../../../docs/portfolio/COMPETITIVE_RESEARCH.md) before the labs. Run from repository root:

```sh
python -m unittest discover -s tests -p 'test_competitive_research.py' -v
```

The command checks software, not learner mastery. If a kernel test is skipped, record that fact; do not report it as replayed. For actual kernel work use the pinned Lean/Mathlib setup described in the linked source and preserve the exact theorem statement and checker output.

## Weekly labs

| Week | Topic | Assignment | Required submission |
|---|---|---|---|
| 1 | Proposal contracts | Inspect request identity, reviewed recipe grammar and an offline invalid proposal. | Request/response example and rejection reason |
| 2 | Independent checking | Compare a valid reviewed tactic with a wrong-goal or unsupported recipe; do not execute raw model-supplied source. | Exact target, replay receipts and negative control |
| 3 | Benchmark design | Study THEOREM_BENCHMARK.md; freeze a small disjoint test corpus and report unresolved/timeouts in the denominator. | Corpus digest, policy and scoring table |
| 4 | Provider comparison | Use deterministic offline proposals to exercise the protocol; optionally run an authorized cost-limited live trial separately. | Provenance, attempts, cost/limit record and scope caveat |

## Practical examination

Run an offline held-out trial, reject a forged request binding, calculate the success fraction with failures included, and explain why the result is not a live model leaderboard.

Use an instructor-selected unseen variant for the exam; the public worked regression is not a held-out assessment.

## Assessment

For each lab and the exam, a human assessor assigns 0–4 in each dimension: precision, reasoning, reproducibility, falsification, scope. Score 0 = absent/invalid, 1 = major defects, 2 = partial, 3 = substantially correct, 4 = precise and independently defensible. Recommended progression requires at least 16/20 **and** scope ≥ 3, plus explicit artifact reference, reviewer rationale and no unresolved critical defect. Failed or incomplete work is revised; preserve original attempts. Use the [private progression record](../PROGRESSION.md) to record the review; the software does not award a grade, prove mastery, verify reviewer identity or certify a theorem.

## Scope boundary

Retain exact source revisions, inputs, commands and results. Unavailable or failed replay is not a proof. The course teaches the documented supported methods, not arbitrary mathematical completeness or a Millennium Prize result.
