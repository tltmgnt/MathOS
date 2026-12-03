# Eight research acceleration tracks — initial integrated implementation

This milestone integrates eight engineering workstreams without promoting any
canonical proof claim. It builds on the existing theorem memory, adaptive
research, portable recipes, topology infrastructure overlay and benchmark.
The new functionality is intentionally scoped rather than a claim that the
eight research problems are finished.

| Track | Implemented here | Remaining boundary |
|---|---|---|
| Python-to-Lean refinement | Exact compactness certificate radius inequality translated to a closed Nat goal, fresh admission/replay | Translation and full infinite-space theorem not kernel refined |
| Cross-domain lemma synthesis | Forward chaining of caller-supplied, checked, explicit same-profile implications, with dependency-preserving composition | Automatic discovery of new domain bridges and higher-order inference |
| Advanced independent benchmarks | Frozen external corpus runner with a whole-trial POSIX wall limit, proof replay and review packet | Independent advanced corpus, repeated resource-isolated measurements, actual external data |
| Induction/invariants | Reviewed natural-number induction tactic in pinned Mathlib | Generic invariant induction contract; automatic induction hypothesis/invariant discovery still open |
| Automated gap resolution | Durable typed subgoal agenda linked to known TGA track/gap names, dependency gating and adaptive search | Semantic translation of prose gaps and actual sufficiency for canonical theorems |
| Distributed memory | JSON requests and replay-gated portable proof exchange between independent stores | Network authentication, multi-host deployment, leases/replication consensus |
| Continuum/compactness | Exact weighted Hilbert net-radius scalar link with input recomputation and tamper rejection | A conditional Cauchy transfer contract for general pseudometric spaces; arbitrary weak compactness, PDE and nonlinear limit formalization remain open |
| Independent review | Digest-bound handoff with exact corpus, results, replay and explicit unreviewed statuses | Actual independent reviewers, literature novelty, acceptance |

## Example: weighted net-radius refinement

```python
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.weak_compactness import compactness
from mathos.research.research_acceleration import refine_compactness, replay_compactness

m = TheoremMemory("research.sqlite")
try:
    c = compactness("3/7", 2, "1/3")
    p = refine_compactness(m, "3/7", 2, "1/3", c)
    replay_compactness(m, "3/7", 2, "1/3", c, p)
finally:
    m.close()
```

This proves the integer inequality corresponding to the concrete rational
tail + rounding < epsilon squared certificate. It does not prove the Python
translation correct in Lean or the general infinite-dimensional conclusion.
The general weighted tail comparison remains in formal/MeasureCompactness.lean.

## Typed gap and distributed work

Create a GapAgenda over the central TheoremMemory. Submit a closed UMIR
graph, reviewed profile, track and gap key (see topological_gaps.TRACKS).
Prerequisite IDs must already exist. The agenda replays prerequisite proofs
before issuing a request or accepting a result; a quarantined dependency
blocks later work. A subgoal is not the original research gap and no canonical
claim is marked resolved. Caller-provided dependency edges are scheduling
constraints, not a proof of entailment.

Transfer the JSON returned by agenda.request(job) to another machine with a
trusted pinned Lean environment. On that worker call solve_request(memory,
request, actions=...) or construct a worker_packet from an existing exact
proof. Transfer that JSON back and call agenda.accept(job, packet).
The receiver imports and replays all recipes; the digest is integrity only,
not authentication. Central SQLite is single-writer. Transport is caller
managed (e.g. authenticated file exchange). Never run untrusted executables
or share a live SQLite database across hosts. Duplicate valid packets are
safe; partial independently verified records can remain after failed import.

synthesize_bridges(memory, facts, rules, profile=..., budget=...) proposes
closed consequents of supplied implication proofs by exact rendered premise
matching and checked memory composition. Rules must have explicit terms.
Track/domain names do not grant typing or proof authority.

## Independent benchmarking and review

Use theorem_benchmark_cli digest to freeze a curator-provided corpus before
execution. research_review.run_trial runs the existing blind evaluation in
a fresh POSIX process group with per-kernel and whole-trial wall limits.
No CPU or RAM isolation is claimed; run under an independently controlled
container/cgroup for performance comparison. A timeout is unresolved
experimental evidence, not a mathematical refutation.

research_review.review_packet replays the entire result package and binds
it to the corpus digest and supplied revision, alongside explicit
not-reviewed statuses. verify_review_packet reconstructs it, so changing a
review status and recomputing a digest cannot simulate independent review.
An actual independent reviewer should issue a separate report, not edit the
generated packet. No externally curated advanced corpus or peer review is
claimed in this PR.

## Verification

```sh
python -m unittest discover -s tests -p 'test_research_acceleration.py' -v
# With pinned Lean and built pinned Mathlib:
MATHOS_TEST_LEAN=1 MATHOS_MATHLIB_ROOT=/path/to/mathlib4 python -m unittest discover -s tests -p 'test_research_acceleration.py' -v
```

CI runs both offline controls and actual kernel replay. No new theorem
claim, independent benchmark performance, full refinement or Millennium
solution is asserted. New CI must complete before verification is confirmed.

## Operator CLI and general conditional contracts

Use `python -m mathos.research.research_acceleration_cli --help` for file-based
submit, request, solve, accept, status and step operations. Supply the central
and remote worker database paths separately. The new formal/ResearchAcceleration.lean
checks generic natural-step invariance and conditional Cauchy transfer in an
arbitrary pseudometric space. Neither infers that a PDE family satisfies the
required invariant or vanishing-error assumptions.

## Automatic weighted invariant synthesis

The natural_invariants engine discovers nonzero nonnegative integer weights
for a supplied natural affine transition x' = A x + b. It checks the exact
column inequalities w^T A <= w^T and w^T b = 0, then constructs a closed
universally quantified UMIR obligation for the actual full transition.
The pinned Mathlib omega strategy must prove the one-step nonincrease
before a result is reported as kernel_checked. The generic invariant_all
contract gives the separate induction principle; the Python engine does
not automatically build a trajectory theorem or arbitrary nonlinear invariant.

```python
from mathos.research.natural_invariants import discover
# Given a TheoremMemory with a pinned Mathlib checkout:
for event in discover(memory, [[0,2],[0,0]], [0,0], max_weight=2, budget=8):
    print(event["status"], event["certificate"]["weights"])
```

The weight (1,2) is sufficient in this example; (1,1) fails. A bounded
search that finds nothing is inconclusive. No PDE invariant or prize
claim follows from this finite natural-state model. New CI pending.
