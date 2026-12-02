# Lab preregistration and outcomes protocol — R16/R17/R24

The visible pilot compares native domain verification against the v1
evidence envelope using the same producer, tasks and verification allowances.
It tests preservation of observations and wrapper overhead, not broad
mathematical superiority. The protocol is a draft, not an external
registration. No independent held-out cases are included.

## Frozen design

- Unit: one case in one arm; every case attempted once per arm.
- Baseline: native domain replay. Intervention: envelope replay.
- Same source commit, corpus, per-case wall timeout and nominal work/check
  caps; alternate arm order using the recorded deterministic seed.
- Primary metric: matched cases divided by all frozen cases.
- Report paired match difference, exact outcome disagreements, all status
  counts, per-arm elapsed wall time and declared preparation cost.
- Missing, timed-out, rejected, inconclusive and incorrect outcomes are
  nonmatches. No retry, substitution or post-hoc exclusion.
- This pilot is descriptive; no population confidence interval or
  independence claim. Preparation time not previously recorded is unknown.

Wall-clock limits apply to the experimental subprocess, not the mathematics.
Instrumented work units are not complete CPU or memory accounting.
Elapsed time includes process startup, and sequential timing may be affected
by the environment; comparisons are descriptive.

## Reproduce the visible pilot

```sh
mkdir -p lab-output
sha="$(git rev-parse HEAD)"
cp docs/portfolio/LAB_PLAN.v1.json lab-output/plan.json
python -m mathos.research.lab_evaluation pilot-corpus > lab-output/corpus.json
python -m mathos.research.lab_evaluation freeze --plan lab-output/plan.json --corpus lab-output/corpus.json --source-sha "$sha" > lab-output/frozen.json
python -m mathos.research.lab_evaluation run --frozen lab-output/frozen.json --corpus lab-output/corpus.json --source-sha "$sha" > lab-output/report.json
(cd lab-output && sha256sum plan.json corpus.json frozen.json report.json > SHA256SUMS)
```

The dedicated CI job preserves these visible artifacts even when an arm
fails. A CI job success means that the reporting procedure completed,
not that all mathematical cases matched. It is not scientific publication.

## Independent evaluation handoff

1. An external evaluator selects and freezes unseen cases, expected
   observations, scope, and contamination controls before the system sees
   them. The current runner supports existing domain-router obligations;
   independent advanced theorem proofs also require a separate formal
   corpus and appropriately matched proof-search baselines.
2. Agree on hypotheses, case count, resource ceilings, scoring, statistical
   analysis and exclusion policy before running. Register the frozen design
   and corpus commitment in a durable timestamped registry; keep private
   keys and cases outside the repository when necessary.
3. Record the actual registration reference, selected commit, preparation
   time and environment. For a compatible externally supplied domain corpus,
   set scope to external_candidate and registration status to
   declared_registered, then freeze and execute the approved plan.
   These metadata do not authenticate independence or registration.
4. Publish full outcomes, negative results, resource usage and deviations
   with artifact hashes. Do not silently revise the registered plan.
5. Provide the artifacts to a separate evaluator for independent replay,
   discrepancy reporting, and documented acceptance review.

R16, R17 and R24 have draft/implementation support only. No genuine
preregistration, published independent outcomes or reproduction is asserted.
R15 and R18 require external participants and remain blocked.
