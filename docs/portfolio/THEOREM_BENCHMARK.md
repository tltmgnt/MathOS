# Mathematical theorem reconstruction benchmark

The benchmark adds an externally supplied, precommitted corpus interface
and a public-source reconstruction starter corpus to the unified
research frontier (#378). The starter corpus contains fifteen manually
translated or specialized propositions: three training cases, ten
positive test cases and two authored false test cases. Positive
statements reference actual declarations in the pinned Mathlib v4.14.0
source: multiplication associativity and permutation laws, order
transitivity, and De Morgan's law. The false controls are deliberately
authored arithmetic mutations. These are elementary public-library
reconstruction tasks, not independent advanced theorem benchmarks.
The referenced source declarations are public and can be available
to Mathlib's tactics; this measures reconstruction, not novelty.

## Freeze an external corpus

A corpus JSON object has version theorem-benchmark/v1, name and cases.
Every case has id, split (train or test), family, profile, graph (UMIR),
expected (prove or refute), and source with url, revision, symbol and
mapping (specialization, translation, adversarial_mutation or external).
Source correspondence and expected labels require human semantic review.
The validator rejects duplicate exact goals, families crossing the split
and cross-split syntactic alpha-equivalence or explicit negation within
the same profile. It cannot detect all semantic leakage, renamed
families or prior exposure in training data or imported libraries.

```sh
python -m mathos.research.theorem_benchmark_cli public-corpus corpus.json
python -m mathos.research.theorem_benchmark_cli digest corpus.json
```

For a genuinely independent evaluation, have a separate evaluator
construct an external corpus, review the formal translations and
precommit its SHA-256 before execution. The canonical digest binds
the complete corpus, including source provenance, split and labels.
A digest alone does not establish an independent curator or holdout.

## Paired evaluation

```sh
python -m mathos.research.theorem_benchmark_cli run corpus.json package.json \
  --digest PRECOMMITTED_SHA256 --actions 24 --timeout 60 \
  --mathlib-root /path/to/pinned/mathlib4
```

Each search receives only the exact graph and profile, never the
expected direction, family, case label or source symbol. Proving the
proposition and proving its negation are interleaved. Failure to prove
either yields unresolved. A checked negation is a positive proof of
the refutation, not an inference from exhausted tactics.

Three policies are compared on the same test cases:
- fixed_tactics: reviewed tactics in fixed order, empty memory.
- cold_adaptive: adaptive search and recursive proof discovery, empty memory.
- trained_adaptive: adaptive search with a snapshot of memory built from
  train cases only; each test gets its own copy of that same snapshot.

Test cases never update the training snapshot or later test memories.
Training uses the same blind search, not expected labels. The warm
policy measures a combination of learned ranking and proof memory,
not an isolated causal estimate of strategy improvement.

The requested action budget counts high-level search calls, not kernel
invocations, and policy actions differ in granularity. Timeout is per
backend subprocess call, not a total wall-clock budget. CPU and memory
are not hard isolated by the runner. Timings and attempt histories are
diagnostic, not cryptographically authenticated or independently replayed
performance evidence. No speedup is claimed without actual experiments.

## Independent proof-content replay

```sh
python -m mathos.research.theorem_benchmark_cli verify corpus.json package.json \
  --digest PRECOMMITTED_SHA256 --timeout 60 \
  --mathlib-root /path/to/pinned/mathlib4
```

Each resolved case exports dependency-first immutable proof recipes.
The verifier imports into a fresh theorem store and checks the exact
goal or exact negation in the pinned kernel, independently of the run
store. It verifies case/policy coverage and recomputes matched,
contradicted_label or unresolved outcomes. A contradicted label is
retained as evidence for curator review, not silently discarded.
Unresolved rows cannot contain proofs. A valid package proves only
its resolved formal propositions, not that all recorded search
histories occurred or that an unresolved case is unprovable.

The manual Public theorem reconstruction evaluation GitHub workflow
records the engine revision, corpus digest, package, summary and
fresh replay report as artifacts. The normal Mathlib CI runs regression
controls including real proof/refutation replay and a public-source
specialized real multiplication law; the full public experiment is
manual, not a prerequisite that has already run.

## Scope and next work

This evaluation is for the existing structured Lean representation,
not arbitrary mathematical text. It neither generates new deep theorem
statements nor certifies their novelty. Full-library access can permit
direct theorem reuse; the benchmark does not claim theorem withholding.
The public cases are authored translations of externally sourced
statements and are not a secret held-out benchmark. Independent advanced
corpus construction, formalization of more domain-specific obligations,
theorem dependency withholding, resource-isolated repeated trials,
statistical comparisons and expert novelty/semantic review remain
outstanding. No Millennium Prize solution or advanced performance
result is claimed.
