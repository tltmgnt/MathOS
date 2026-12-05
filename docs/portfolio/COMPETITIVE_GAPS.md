# Competitive excellence and Topological Gap Analysis

The objective is to close explicit engineering acceptance gaps rather than
assign an unsupported perfect competitive rating. This model is separate
from the seven Millennium infrastructure tracks and canonical Clay claims.

## Ten acceptance gates

| Gate | Required evidence | Scheduling prerequisites |
|---|---|---|
| inventory | Exact inventory audit for a frozen external mapping | None |
| proof_replay | Fresh kernel replay of at least one matched external-policy benchmark proof | None |
| live_provider | Independently observed execution with a real pinned learned model | None |
| competitive_results | Held-out comparisons under documented equal resource budgets | inventory, proof_replay, live_provider |
| semantic_refinement | End-to-end formal verification of translation and certificate semantics | None |
| consolidation | Selected research branches integrated with fresh release CI | None |
| distributed | Multi-host authentication, recovery, rotation and isolation | consolidation |
| hosted | Actual deployed interface, connected research backend and access controls | consolidation, distributed |
| security | Independent robustness and security assessment | distributed, hosted |
| independent_review | Independent semantic, novelty and scientific review | competitive_results, semantic_refinement, security |

The existing exact TGA antichain solver computes minimal completion sets,
common obligations and minimal blocking sets for proof assurance, competitive
evaluation, deployment and their joint excellence target. Its independent
finite truth-table oracle checks all ten open leaves (1024 assignments).
Reports are replayed from scratch. Scheduling frontier order uses the number
of downstream gates unblocked; this is not mathematical difficulty,
probability of success or a performance score.

## Reproduce

    python -m mathos.research.competitive_gaps --output gap-report.json
    python -m mathos.research.competitive_gaps --verify gap-report.json

Supply --evidence bundle.json with exactly manifest, corpus and package keys.
The manifest and corpus use the existing frozen inventory/benchmark contracts;
package may be null or an existing theorem-benchmark evidence package.
Use --mathlib-root and --lean if required by the formal profile.

Two gates currently have scoped artifact verifiers. Inventory closure means
only that the supplied inventory matches the mapped corpus; independent
curation, full official coverage and translation fidelity are NOT established.
Proof replay closure means a resolved proof was checked afresh; it does not
prove that a live external provider generated it. A deterministic test proposer
cannot close the live-provider or competitive-results gate. Seven other
gates deliberately remain open pending independent acceptance mechanisms.
Consolidation has a separate, opt-in live release evidence check.
A default report with no evidence intentionally reports zero verified gates;
it is not a claim that MathOS has no capabilities. Do not divide gate counts
by ten to infer a product rating.

Changing a status, digest or nested TGA packet is insufficient for acceptance:
verify() reconstructs the report with separately supplied inputs. No mathematical
claim, scientific novelty, benchmark superiority or canonical prize status
is promoted. CI publishes an evidence-free baseline and runs adversarial tests,
including actual pinned Lean proof replay.

## Exact release consolidation gate

The fixed acceptance scope is PRs #451, #452, #453 and #458. On an operator-selected
full release SHA, the live auditor verifies ancestry on main, merged-main PR
identity and inclusion of every selected merge commit. It then requires successful
completed push or workflow_dispatch runs on that exact main commit for the
pinned Mathlib, competitive TGA, proof dependency, TOPO-406 and TECT evidence
workflows. The latest relevant run for each workflow must pass; PR-only checks,
forks, older commits, queued checks and incomplete API history cannot close
the gate.

    python -m mathos.research.release_evidence RELEASE_SHA
    python -m mathos.research.competitive_gaps --release-sha RELEASE_SHA --output release-gap-report.json
    python -m mathos.research.competitive_gaps --release-sha RELEASE_SHA --verify release-gap-report.json

The API is fixed to the public MathOS repository on GitHub HTTPS. Optional
MATHOS_GITHUB_TOKEN is a read-only token from the environment, never part of
the report. Rechecking may yield a different report when CI or ancestry changes.
The baseline dashboard remains offline. Live queries are intentionally not
executed in pull-request tests; those tests inject simulated API responses only
to validate acceptance and rejection logic. The live gate trusts GitHub and the
repository maintainers, not independent runner attestation; it is scoped to these
four PRs and five workflows, not a complete audit of all future branches.

## Repeated comparative trials

Run separate fresh processes for each policy and repetition, rotate policy order,
apply the same configured trial wall and action limits, and include every
timed-out or failed trial in the denominator:

    python -m mathos.research.competitive_trials corpus.json trials.json --digest FROZEN_DIGEST --revision SOURCE_COMMIT --repetitions 3 --policy fixed_tactics --policy cold_adaptive --mathlib-root /trusted/mathlib4
    python -m mathos.research.competitive_trials corpus.json trials.json --digest FROZEN_DIGEST --verify --mathlib-root /trusted/mathlib4

Select external_proposer explicitly after configuring the provider. The same
action budget does not mean equal model computation, tokens or CPU cost.
Proof content, complete trial coverage and summary arithmetic are replayed;
execution timing and isolation remain externally measured. This tooling does
not close the live-provider or competitive-results gate on its own.

## Opt-in live prover workflow

After merging the workflow into main, configure a protected GitHub environment
named competitive-prover, with environment variables MATHOS_PROVER_ENDPOINT
and MATHOS_PROVER_MODEL and secret MATHOS_PROVER_API_KEY. Restrict deployments
to main and require an operator review where available. Use an approved
provider, pinned model identifier and a key with a small spending limit.

Manually dispatch "Opt-in live learned prover comparison" on main. The workflow
freezes the existing authored public starter corpus, runs repeated fixed-tactic
and learned-proposer comparisons, then replays proof content in a separate
step without provider credentials. It does not run on PRs or automatically
spend API credits. Artifacts contain public goals and proof evidence, not keys.
The starter comparison is not an independent native MiniF2F/ProofNet/PutnamBench
benchmark and does not automatically close the live-provider gate.

## Local dashboard

The existing loopback-only REMETHEON dashboard exposes a separate read-only
/api/gaps endpoint for the baseline engineering acceptance model. It lists the
open gates and scheduling frontier without treating database record counts as
verified gates or mathematical evidence. Run the CLI with real evidence for
an evidence-bound assessment.

## Next implementation focus

Consolidate verified research branches, integrate a real prover with an immutable
model version, independently curate complete native benchmark mappings, run
resource-isolated repeated trials, and create independent review/acceptance
mechanisms for the remaining gates. Engineering acceptance does not substitute
for external scientific validation.

### Reproduce the release, scalar refinement and proof-review checks

From a checkout of the selected release, an operator with Actions write access
can run `python -m mathos.research.dispatch_release_checks RELEASE_SHA`.
This requests missing workflow runs after checking the current main head.
Admission still requires completed runs on the exact SHA via
`python -m mathos.research.release_evidence RELEASE_SHA`.

Generate the replayed Wiener certificate with
`python -m mathos.research.ns_certificate_lean /tmp/SmallDataReplay.lean`.
Run `lake env lean /tmp/SmallDataReplay.lean` from the pinned Mathlib checkout.
The generated proposition binds the actual norm, ball radius, viscosity and
decay estimate. The analytic continuation implication and the norm bound
are explicit hypotheses. A second theorem shows that removing the bound
invalidates universal ball invariance.

Run `python -m remetheon.proof_review_benchmark` to score shared open
dependencies on five frozen, project-authored graphs against a direct-input
comparator. Cases were authored separately from the existing analyzer and
include alternative and closed routes. The score measures structured graph
reasoning. Expert adjudication and a blinded human review study remain open.

### Kernel binding for a small-data certificate

The Mathlib workflow publishes `ns-small-data-kernel-binding`. Its JSON records
the original arguments and canonical domain certificate, Lean version, Mathlib
revision, manifest digest, generated source digest, exact declarations, direct
application dependencies, and the kernel's transitive axiom report for each
declaration. The scalar conditions are closed arithmetic propositions. The
decay theorem additionally requires the initial norm bound and the analytic
continuation rule stated in its binders.

The [checked example](../../evidence/navier-stokes/small-data-kernel-binding.json) includes four audited declarations, including the finite Fourier norm equality. To reproduce a downloaded binding against the trusted pinned Mathlib checkout:

    python -m mathos.research.ns_certificate_lean receipt.json --mathlib-root /path/to/mathlib --verify

Verification regenerates the certificate and source and invokes Lean again.
For another supported certificate, call `bind(inputs, certificate, mathlib_root)`
in `mathos.research.ns_certificate_lean`. The binding digest identifies the
record; successful fresh replay establishes its contents.
