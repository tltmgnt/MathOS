# ATGA-R 01–03: TopoRepair integration

The bridge reuses MathOS interface TGA and the independently maintained
TopoRepair-Universal offline impact planner. The planning module does not vendor TopoRepair, call live models, run gate
scripts, write target patches, or authorize release. A separate experimental
executor is described below.

## Reproduce

From the MathOS repository root, use a separate local checkout:

```sh
git clone https://github.com/tltmgnt/TopoRepair-Universal.git /path/to/reviewed-tru
git -C /path/to/reviewed-tru checkout --detach 65d04ec12495374a79572614496fec4020a3a27e
python -m remetheon.research.atga_repair /path/to/reviewed-tru --target accessible_entry > atga-plan.json
python -m remetheon.research.atga_repair /path/to/reviewed-tru --target accessible_entry --verify atga-plan.json
ATGA_TRU_CHECKOUT=/path/to/reviewed-tru python -m unittest discover -s tests -p test_atga_repair.py -v
```

The planner checks the checkout HEAD and exact Git blob fingerprint of
toporepair.py, then runs a copied pinned module with isolated Python import
settings in a temporary directory. This is not a hostile-code sandbox or
an authenticated upstream release signature. Use a trusted Git/Python runtime
and independently reviewed upstream revision. No other TopoRepair modules
are executed. The response digest, complete affected-node set and dependency
ordering are checked against an independent finite fixed-point computation.

Each TGA minimal completion set is expanded to include its transitive
scheduling prerequisites. Score = sum of configured nonnegative integer
gate costs + risk_weight * number of distinct affected gates. The defaults
are unit costs and unit weight. Costs are estimates; the impact count is not
a probability or empirically calibrated risk score. Supply an exact JSON map
of all ten gates with --costs, and the same map and --risk-weight when
replaying. The score ranks modeled completion routes, not arbitrary plans.

The current accessible_entry voice route acquires notation through the tutor
scheduling prerequisite. This exposes the discrepancy between the acceptance
route and implementation scheduling, without silently changing the TGA model.

## Handoff

Each selected task names a source observation, prerequisite list, acceptance
criteria and advisory status. All ten gates remain open, so only root tasks
are review-ready. These criteria are specifications, not executable verifiers.
A maintainer must review task scope, create a bounded repair plan against exact
source digests, and independently review the plan and validation scripts.
TopoRepair's repair.py supports an explicitly approved single literal
replacement with baseline regression and three candidate gates. It cannot
create arbitrary features from this task list. Do not execute operational repairs while upstream release disposition is HOLD.
The experimental executor permits only explicitly approved validation in
disposable workspaces on a reviewed nonproduction runner; never run candidates
if sandbox acceptance is missing.
Do not bypass the isolation backend; it has no unsandboxed fallback in
required mode. No gate may close merely because a repair report has a digest
or because model advisers agree.

The next stages require a separately approved implementation agent,
gate-specific reproducible acceptance verifiers, independently trusted source
and runner provenance, evidence persistence and revocation, and a dashboard.
Recompute the TGA model only after validated acceptance evidence can be bound
to the exact reviewed source and scope. This bridge deliberately does not
invent that evidence. No repository automatically edits itself or deploys.

## ATGA-R 05 — bounded autonomous candidate execution

The separate executor tries up to four operator-supplied literal replacements
against the same baseline in approved order. It stops at the first passing
candidate. A candidate is never applied to the original checkout.

Use only a separately reviewed, unprivileged, disposable Linux runtime with
the required isolation infrastructure and fresh acceptance evidence. The
executor verifies pinned TopoRepair commit and Git blob IDs for all three
executed modules and requires a fresh actual Bubblewrap capability probe.
There is no fallback to trusted host gate execution. The probe is scoped;
it is not independent security assurance or aggregate resource containment.

Prepare a campaign JSON with the following exact fields:
- schema: "mathos.atga-campaign/1"
- planning_digest: digest from a freshly generated default unified ATGA plan
- gate: a review-ready gate in that plan (currently workspace or privacy)
- target: that gate's recorded source path
- files: map of all reviewed relative source/gate paths to SHA-256 digests
- old: exact uniquely occurring literal in the target
- replacements: ordered list of one to four distinct replacement literals
- gates: map of regression, security, independent-check to three distinct
  reviewed Python scripts in files, none of which is the target

The regression script must exit 42 on the baseline and 0 on an acceptable
candidate. Security and independent-check must exit 0 on the candidate.
Scripts and complete manifest must be independently reviewed before approval;
the executor cannot establish that a script's assertions are sufficient.
No target code or gate script is executed directly on the host by the bridge.

Generate and inspect the exact campaign digest locally:
```sh
python -c 'from remetheon.research.atga_execute import read_json,fingerprint; print(fingerprint(read_json("campaign.json")))'
```

After independently reviewing the campaign, source manifest, scripts, runner
and exact digest, the operator may opt into the nonproduction experiment:
```sh
python -m remetheon.research.atga_execute /path/to/reviewed-tru /path/to/source campaign.json --approve-sha256 REVIEWED_DIGEST --allow-experimental-run > execution-report.json
```

Do not treat a report digest as authorization or provenance. A passing
candidate report includes a unified diff independently reconstructed by the
bridge and exact candidate digest. Failed attempts contain no patch.
The report remains HOLD and zero verified interface gates. The source is
not edited and no commit, merge, publication or deployment occurs.

Tests cover approval, actionable frontier, stale snapshot, failed probe,
alternative selection, forged patch, no-passing-candidate behavior and
source preservation. The optional real fixture is mandatory in the dedicated
CI sandbox job and uses only a synthetic source tree with a deliberately
failing first candidate. It is not a real MathOS interface feature repair.

```sh
python -m unittest discover -s tests -p test_atga_execute.py -v
ATGA_EXECUTION_TRU_CHECKOUT=/path/to/reviewed-tru python -m unittest discover -s tests -p test_atga_execute.py -v
```

Remaining: multi-file/new-file feature generation, independently reviewed
production containment and acceptance policy, actual feature-specific
verifiers, persistent revocable evidence, recursive gate closure and
maintainer-approved application of patches. No automated production
execution is authorized while upstream remains HOLD.

## ATGA-R 06 and partial 07 — governed acceptance and recursive replanning

The new atga_acceptance module recomputes exact TGA routes and cost-aware
task frontiers after accepting scoped reviewer statements. It never consumes
a passing repair report as sufficient evidence for feature acceptance.
This is review-authenticated closure relative to the authored engineering
model, not independent measurement. All real gates remain open until actual
evidence is supplied. No operational review credentials are provisioned.

Inputs must be kept outside the clean candidate Git checkout. Review the
exact commit and tree (git rev-parse HEAD and git rev-parse HEAD^{tree}).
Each statement has exactly these fields:
- schema: "mathos.atga-review/1"
- subject: {"commit": exact commit SHA, "tree": exact tree SHA}
- gate: a known interface gate
- decision: "accept"
- criteria: map of each required criterion identifier (see CRITERIA in
  atga_acceptance.py) to a nonempty list of relative evidence artifact paths
- artifacts: map of those paths to exact SHA-256 byte digests

Each receipt has statement and signatures. The latter maps technical and
independent to HMAC-SHA-256 authentication codes computed with ac.mac
(statement, role, configured reviewer ID, private key bytes). Both roles
must inspect actual criterion evidence and independently agree on the exact
statement before authenticating it. A symmetric MAC authenticates possession
of a secret, not independence, authorship of tests, nonrepudiation or truth.
The verifier can forge a MAC if it has the keys. Use independently reviewed
public-key provenance in a production replacement.

An independently controlled local trust JSON contains schema
"mathos.atga-trust/1", reviewers (technical and independent, each with
distinct id and distinct 32-byte random key encoded as 64 hex characters),
and revoked (list of statement SHA-256 digests). Never commit or transmit
these secrets in evidence or reports. Store trust with restrictive filesystem
permissions (0600) in a trusted private directory. The CLI checks private
mode and paths outside the candidate, but the operator is responsible for
key custody and the integrity and freshness of the trust policy. Revocation
is an external trusted input, not an append-only authenticated ledger.
Use ex.fingerprint(statement) to identify a revoked statement.

Run with the receipts JSON array (initially empty) and private artifact and
trust paths:
```sh
python -m remetheon.research.atga_acceptance /path/to/reviewed-tru /path/to/source /private/artifacts /private/receipts.json /private/trust.json > /private/replan.json
python -m remetheon.research.atga_acceptance /path/to/reviewed-tru /path/to/source /private/artifacts /private/receipts.json /private/trust.json --verify /private/replan.json
```

All criterion artifacts are hash-checked, and reviewed gate source paths
must be regular committed files. Every accepted descendant requires accepted
scheduling prerequisites. Revoking a prerequisite reopens its descendants;
a changed release invalidates old receipts (remove stale receipts and obtain
fresh reviews). Missing, forged, dirty or stale evidence cannot establish
closure. Recompute after each reviewed receipt batch; exact TGA replay,
independent impact check and ranking produce the next actionable frontier.
The report distinguishes review-accepted gates from independently measured
gates (always zero in this module); release remains HOLD even when all
modeled targets have review statements. No production execution or
deployment authorization is produced.

The baseline executor CLI still uses its original planning schema. The
review-driven cycle below bridges fresh replans to independently approved
campaigns for newly eligible gates. A replan never grants execution permission. Tests use
synthetic reviews, not evidence of actual interface functionality.

## ATGA-R 07 — bounded recursive remediation handoff

atga_cycle connects the review-driven replan to the existing isolated
executor. Its public step recomputes the current release's acceptance,
requires a campaign digest approved against that exact replan, checks the
manifest against regular committed blobs, and passes only a disposable
snapshot to the existing executor. It rechecks source and acceptance
after execution. The internal shared execution mechanism is not an
authorization boundary for arbitrary Python callers.

Use the same campaign schema as before, but planning_digest is now the
digest from atga_acceptance for the current target and release. All manifest
files, including reviewed validation scripts, must already exist in the
committed tree. The CLI uses default costs and risk weight.

```sh
python -m remetheon.research.atga_cycle /path/to/reviewed-tru /path/to/source /private/artifacts /private/receipts.json /private/trust.json /private/campaign.json --approve-sha256 REVIEWED_CAMPAIGN_DIGEST --allow-experimental-run > /private/round1.json
```

On success, the checkpoint contains the selected candidate byte digest and
patch digest plus the validated execution evidence; retain its exact digest
outside the checkout. It does not close a gate. A maintainer must separately
review and apply the candidate, commit it as the sole file change in a direct
single-parent successor commit, and obtain new dual-reviewed receipts on that
exact release for the repaired gate and all previously accepted gates. A
failed campaign has no successor candidate; revise and explicitly approve a
new campaign on the unchanged release instead.

After regenerating the acceptance plan and independently approving the next
campaign, resume:

```sh
python -m remetheon.research.atga_cycle /path/to/reviewed-tru /path/to/source /private/artifacts /private/new-receipts.json /private/trust.json /private/next-campaign.json --approve-sha256 NEW_REVIEWED_CAMPAIGN_DIGEST --previous /private/round1.json --previous-sha256 INDEPENDENTLY_RETAINED_ROUND1_DIGEST --allow-experimental-run > /private/round2.json
```

The successor must contain the exact selected candidate bytes and preserve
the file mode, with no unrelated changes. The target must remain the same.
Prior checkpoints are linked by digest, not authenticated execution
provenance. Current receipts and approval are required independently of
the prior checkpoint. Revocation or missing re-review blocks progress.
Once a modeled target has no remaining tasks, stop at its reviewed replan;
no further campaign can be eligible.

The Python run API supports up to three preapproved release snapshots per
call (source, receipts, campaign, approved), with each transition checked.
It stops after a failed candidate; invalid transitions raise rather than
running another campaign. The CLI is deliberately one round at a time.
No application, commit, reviewer authentication code generation, or release
authorization is automated. A fresh human-approved successor is necessary;
this is resumable bounded remediation, not unattended self-modification.

Regression tests exercise the transition contract with mocked execution,
and the dedicated sandbox CI adds a real two-round synthetic fixture using
pinned TopoRepair, fresh authenticated fixture reviews and explicitly staged
successor commit. Fixture evidence is not actual interface acceptance.
Operational execution remains HOLD. A separate trust/provenance review,
feature-specific tests, and arbitrary feature generation remain outstanding.

## ATGA-R 08 — interactive offline dashboard

Export a standalone HTML control center with no server, external scripts,
network requests or browser access to reviewer keys. Open the generated file
in a browser. A baseline view requires no TopoRepair checkout:

```sh
python -m remetheon.research.atga_dashboard --output /private/atga-baseline.html
```

Import a previously generated planning or acceptance report and optional
execution, round or cycle reports (repeat --history for additional reports):

```sh
python -m remetheon.research.atga_dashboard --plan /private/replan.json --history /private/round1.json --output /private/atga-dashboard.html
```

The topology inspector highlights downstream impact and shows the acceptance
criteria and prerequisites for each gate. The route comparison presents
estimated cost, affected gate count and score. Acceptance, blocked reviews,
revocation hashes, candidate gate outcomes and checkpoint links are displayed
as reported. Imported envelopes are checked for digest consistency and
selected structural invariants; a rehashed forged report may still pass.
The dashboard does not authenticate reviewers or independently replay history.
For trust decisions use the acceptance and cycle protocols above.

Patch content is omitted by default. Explicitly pass --include-patches to
include up to 128 Ki characters of the selected candidate's patch. This may
expose sensitive source text; inspect exports before sharing. Only selected
fields are projected; never supply trust files, credentials or raw evidence
artifacts as input. The exporter rejects duplicate JSON keys, excessive
report sizes, nested cycles, duplicate displayed checkpoints, invalid
dispositions and inconsistent route scores. A CSP disables network access
and allows the fixed script by hash; data is rendered as text, not markup.

This is a read-only point-in-time export, not a live monitoring service.
Regenerate after each approved cycle. No browser controls change costs,
revoke reviews, run repairs, apply patches or authorize release. Tests check
Python projection, inert embedding and actual pinned planner output; CI
also checks the emitted JavaScript syntax. Browser compatibility, accessibility
and independent security assessment remain pending. Release remains HOLD.

## ATGA-R 09 — cross-repository engineering benchmark

The fixed acceptance benchmark requires all 59 test methods across ten
native ATGA suites, with the real pinned TopoRepair planner and actual
sandbox fixtures enabled. No skips, missing methods, expected failures or
unexpected successes count as a pass. A fresh isolation probe is required
before running the suites. The six planning targets are also evaluated
three times each for exact deterministic report reproduction. Elapsed
milliseconds are recorded for each suite and planning trial; these are
host-specific observations, not measured end-user performance.

Use a clean reviewed subject checkout and a separate pinned TopoRepair
checkout outside that tree. On a reviewed disposable unprivileged Linux
runner with Bubblewrap acceptance, run:

```sh
python -m remetheon.research.atga_benchmark /path/to/reviewed-tru --allow-synthetic-benchmark --output /private/atga-benchmark.json
```

The report binds the observed subject commit and tree, upstream commit and
module pins, runtime, suite counts, repeated plan digests and observations.
A failed probe or suite cannot produce a PASS. The JSON digest is an
integrity checksum, not authenticated CI provenance. The dedicated workflow
runs the four benchmark harness tests first and then the required benchmark
on a disposable Ubuntu 26.04 runner. The check has not been configured as
required branch protection by this change. Review exact-head CI logs; the
workflow's PR merge checkout may differ from the head SHA.

The regression cases include wrong/stale receipts, candidate retries,
tampering, source preservation, revoked prerequisites and a real two-round
synthetic remediation fixture. The synthetic tests do not repair the actual
MathOS interface or measure competitive superiority. No production
credentials, live models, real interface gate closures, automatic commits,
or release authorization occur. No independent security assessment,
authenticated runner provenance or browser compatibility testing is claimed.
Release disposition remains HOLD even if the benchmark passes.

## ATGA-R 10 — release assurance

See [ATGA security assurance](ATGA_SECURITY_ASSURANCE.md) for the threat
model, release audit CLI, exact-main CI metadata checks and independent
acceptance register. The release auditor distinguishes benchmark summary
consistency and transport-level GitHub observations from independent
provenance and review. Even with all five engineering observations present,
all seven external acceptance requirements remain open and the release
disposition is HOLD. The separate advisory integration is described below.

## ATGA-R 04 — multi-model repair advisory

The pinned TopoRepair collaboration and adapter modules now support
advisory action panels attached to an exact freshly generated baseline
planning context. The context must name an actionable gate and one of the
six enumerated repair categories. Only action selection is supported:
models do not generate or execute patches through this bridge.

Generate a context (no model requests):

```sh
python -m remetheon.research.atga_advisory /path/to/reviewed-tru context --gate workspace --category review-security > /private/context.json
```

For an offline panel prepare a JSON object with context (the complete
generated context), providers (two to ten distinct supported profile names),
and submissions (a map from provider name to a context_sha256 and response
object). Compute the context digest with atga_execute.fingerprint on the
complete context. Provider response shapes follow the pinned TopoRepair
profile contracts. Missing, stale and invalid submissions cannot contribute
to consensus. Offline fixtures are not proof of actual provider authorship.

```sh
python -m remetheon.research.atga_advisory /path/to/reviewed-tru offline /private/panel.json > /private/panel-report.json
python -m remetheon.research.atga_advisory /path/to/reviewed-tru offline /private/panel.json --verify /private/panel-report.json
```

Live mode is a separate experimental path. It requires a request object
with context and models (map of two to four distinct supported providers
to exact reviewed model IDs), an independently reviewed request digest,
and explicit --allow-live for hosted requests and/or --allow-local for
a trusted loopback daemon. The request digest uses atga_execute.fingerprint.
No API keys belong in the request or report. Only the selected provider's
credential environment variable is forwarded to its child process; all
other provider keys are excluded. The pinned adapters send only a fixed
category prompt, not gate names, source, raw logs, review evidence or
campaigns. A local daemon may still forward requests upstream; review it
separately. Each provider is attempted once, with no retry. Live requests
can incur charges, and availability and compatibility are not established.
Do not use operational credentials or invoke live providers until separately
approved under the outstanding upstream and security acceptance requirements.

Offline profiles cover OpenAI, Anthropic, Google, xAI, Meta, DeepSeek,
Mistral, Qwen, Hugging Face and local/custom. The pinned live adapter supports
eight hosted destinations plus local loopback; Meta is offline-only.
The bridge independently aggregates normalized advisory votes, distinguishes
complete agreement from disagreement and incomplete panels, and never
converts a vote into patch approval or gate acceptance. Live observations
are not replayable provider attestations. The current context uses the
baseline actionable frontier only; review-bound successor consultation
is not yet supported. No automatic live requests occur inside repair cycles.

Six regression methods cover pinned offline replay, disagreement, missing
and stale evidence, model validation, explicit opt-in and simulated live
response failure. Actual live compatibility tests require separate approval.
The native benchmark now requires 59 tests across ten suites plus the
existing 18 deterministic planning trials. Benchmark and release audit
bind the advisory module pins and CI requires the named advisory fixture
step. Release remains HOLD.

## ATGA-R 11 — bounded multi-file feature synthesis

The first deterministic feature generator targets the workspace gate.
It constructs four changes against the exact clean Git source: a small
legacy-page instruction, a new standalone workspace server, HTML and JS.
The original solver/welfare interface remains intact. The workspace uses
the existing MathOS deterministic solver, displays its verification status,
supports responsive layout and keyboard form controls, and maintains up
to ten history entries in page memory only. It clears history and ignores
stale in-flight results after reset. The server binds only 127.0.0.1:8001,
checks Host and POST Origin, caps request sizes, restricts paths and uses
no-store and CSP headers. It is not a multiuser or production server.

Generate and replay the candidate against the clean reviewed source:
```sh
python -m remetheon.research.atga_synthesis /path/to/reviewed-tru /path/to/clean-source > /private/workspace-candidate.json
python -m remetheon.research.atga_synthesis /path/to/reviewed-tru /path/to/clean-source --verify /private/workspace-candidate.json
```

The candidate contains exact before/after file digests, UTF-8 contents,
a unified diff and exact subject/plan identities. It refuses existing
feature paths, stale source or unsupported anchors. It does not apply
anything to source. To inspect a patch in a separately reviewed checkout,
extract body.patch from the JSON and run git apply --check. An independent
maintainer must review and approve any actual application. Only after
approved application can the local preview be started with
python -m mathos.workspace and opened at http://127.0.0.1:8001.

The new tests load only reviewed repository-authored template code into
a disposable fixture and exercise the real native solver, local HTTP
host/origin checks, unsupported problem handling, memory-only UI contract,
and deterministic candidate replay. CI also checks JavaScript syntax and
exact-subject git apply --check without applying. These native fixture
tests are not independent browser/accessibility or privacy acceptance.
The aggregate benchmark now requires 59 tests across ten suites plus
18 repeated planning trials; the release audit requires the added steps.
The multi-file generator now has a dedicated isolated validation bridge
(see ATGA-R 12 below); the single-file successor transition is not extended.
No arbitrary model-generated feature, automatic application, or real
workspace gate closure occurs. Release remains HOLD.

## ATGA-R 12 — isolated multi-file candidate validation

The dedicated atga_feature_execute module connects the deterministic
workspace candidate to the pinned TopoRepair run_gate primitive. It does
not modify TopoRepair's single-literal repair API, execute untrusted
candidate code on the host or introduce an unsandboxed fallback.

Prepare a campaign from the exact clean reviewed source:

```sh
python -m remetheon.research.atga_feature_execute /path/to/reviewed-tru /path/to/clean-source > /private/feature-campaign.json
```

The campaign binds commit/tree, candidate and planning digests, six native
source dependencies, three fixed validation scripts, the fixed host wrapper
and the upstream module pins. Review these exact inputs and independently
retain the campaign sha256. On a separately approved disposable unprivileged
Linux runner, opt into experimental validation:

```sh
python -m remetheon.research.atga_feature_execute /path/to/reviewed-tru /path/to/clean-source --campaign /private/feature-campaign.json --approve-sha256 REVIEWED_CAMPAIGN_DIGEST --allow-experimental-run > /private/feature-execution.json
```

A fresh exact campaign replay and successful Bubblewrap probe are mandatory.
The executor creates separate bounded baseline and candidate snapshots.
It runs baseline regression (expected exit 42 because the feature is
absent), candidate regression (native solver and unsupported equation
checks), security (request-handler boundaries without network sockets),
and independent-check (rational substitution and markup/storage contracts).
Every gate is staged separately by the pinned runner; later gates are
blocked after a failure. Only a fully passing candidate is included in
the execution report. The original source and campaign are rechecked
before publication. Reviewable candidate evidence never establishes a
closed acceptance gate or authorizes source mutation.

Six regression tests include an actual pinned sandbox fixture and five
offline controls. CI requires the real multi-file workspace fixture.
The native aggregate benchmark now requires 59 tests across ten suites
and 18 planning trials. Actual browser interactions, accessibility,
aggregate sandbox resource containment and independent reviewer/runner
provenance remain external requirements. A missing-feature baseline
check is not a full legacy behavior regression suite. Multi-file successor
commit verification, arbitrary model-generated candidates and automated
application remain unimplemented. Release remains HOLD.

## ATGA-R 13 — external model candidate intake and comparison

The model candidate bridge exports a bounded feature contract and reference
assets for an external coding agent. It does not call an API or execute
a coding agent; obtain proposals separately with appropriate consent.
The current scope is the workspace HTML and JavaScript only. The Python
server, native solver, legacy-page change and reviewed validation scripts
remain fixed. Provider/model identifiers are reported labels, not proof
of model authorship.

Generate the context:
```sh
python -m remetheon.research.atga_model_candidates /path/to/reviewed-tru /path/to/clean-source > /private/model-context.json
```

Prepare a JSON array of one to four proposals, each containing exactly
provider (known advisory profile), model (valid model identifier),
context_sha256 (the exported context digest), and assets (a map with
exactly mathos/workspace_assets/index.html and
mathos/workspace_assets/workspace.js as keys, and complete UTF-8 LF-
terminated asset text as values). Each asset must be at most 64 KiB.
Do not supply private code, credentials, commands or raw logs to models.
Review the context before any external transmission.

Prepare a digest-bound comparison campaign:
```sh
python -m remetheon.research.atga_model_candidates /path/to/reviewed-tru /path/to/clean-source --submissions /private/proposals.json > /private/model-campaign.json
```

After separately reviewing all proposal bytes and retaining the exact
campaign digest, a reviewed disposable unprivileged Linux runner may
perform experimental isolated comparison:
```sh
python -m remetheon.research.atga_model_candidates /path/to/reviewed-tru /path/to/clean-source --submissions /private/proposals.json --campaign /private/model-campaign.json --approve-sha256 REVIEWED_DIGEST --allow-experimental-run > /private/model-comparison.json
```

All proposals must bind the same fresh context; duplicate provider/model
identities and duplicate or unchanged candidates are rejected. The engine
reconstructs the diff and exact after-file hashes rather than trusting a
model's patch. Every candidate is evaluated with the same pinned
TopoRepair isolation runner and fixed four gates; failures block later
gates. The smallest passing combined asset byte count wins, with the
candidate digest as deterministic tie-break. This is a size heuristic,
not quality, usability, safety or competitive performance measurement.

The isolated fixtures run the fixed Python server and inspect the
proposed assets as inert text/markup. They do not execute untrusted
JavaScript or render HTML. They cannot establish absence of malicious
browser behavior or validate actual UI functionality. Never open
unreviewed assets in a normal browser or apply them to a live repository.
An independent security review and dedicated isolated browser tests
are required before application. Only the selected fixture-passing
candidate is included in the report; all results remain HOLD and zero
verified interface gates. No automatic patch application, agent calls,
publication or release authority occurs.

Six new tests include scope/replay, applicability, approval, failure
blocking, ranking and real pinned sandbox comparison with synthetic
proposals. The aggregate benchmark now requires 59 tests across ten
suites, plus 18 repeated planning trials. Actual model invocation,
backend code generation, multi-file successor transitions and independent
native acceptance remain outstanding.

## ATGA-R 14 — review-bound multi-file remediation handoff

The feature-cycle bridge connects either a deterministic workspace feature
execution or the selected model-asset comparison to an exact Git successor
and the existing acceptance/replanning machinery. The two source checkouts
must be clean; retain the original reviewed baseline separately.

Supply the independently retained execution report digest and approved
campaign digest, the corresponding exact campaign and report, and (for a
model comparison) the original submissions via --submissions. The bridge
reconstructs the campaign and candidate from the baseline, checks the
reported passing gate outcomes, and independently recomputes model
candidate ranking. It does not rerun historical execution or attest
runner provenance. The previous report digest must come from a trusted
external record, not from the candidate itself.

A maintainer must independently review and apply the candidate outside
the bridge. The successor must be a single-parent commit directly after
the original baseline, with exactly the four candidate paths changed.
Modified files preserve their mode, additions must be regular nonexecutable
files, and all committed and working-tree bytes must match. Unrelated
changes, missing paths and stale or revoked review evidence are rejected.
No source modification is performed by this bridge.

With freshly authenticated workspace acceptance on that successor:
```sh
python -m remetheon.research.atga_feature_cycle /path/to/reviewed-tru /path/to/baseline /path/to/successor /private/artifacts /private/receipts.json /private/trust.json /private/feature-execution.json /private/feature-campaign.json --report-sha256 RETAINED_REPORT_DIGEST --approve-sha256 REVIEWED_CAMPAIGN_DIGEST > /private/feature-handoff.json
```

The handoff includes the exact new acceptance replan and next actionable
frontier. For a unified target with only workspace reviewed, the expected
frontier is notation, voice and privacy. Privacy requires actual independent
review, not an automatically generated patch. The candidate itself does not
establish that the workspace acceptance criteria have been satisfied.

To resume an existing bounded single-literal campaign, prepare the exact
next campaign against the handoff's replan digest, independently review
its scripts and source manifest, and add the options
--next-campaign /private/next-campaign.json
--next-approve-sha256 REVIEWED_NEXT_DIGEST
--handoff-sha256 RETAINED_HANDOFF_DIGEST
--allow-experimental-run to the command above. This reruns the handoff
checks and calls the existing isolated cycle step, not a live patch
application. The report embeds the next round checkpoint, which can be
used with the single-file cycle's existing resume mechanism. The next
campaign remains restricted to that executor's source path and literal
replacement contract. No notation or voice feature generator has been
implemented by this handoff, and no arbitrary model code is executed.

Eight regression methods exercise exact successor paths, content and
mode, authenticated review and revocation, tampered reports, model
selection reproduction, next campaign approval, and a real pinned
feature-to-replan fixture. Fixture application and receipts are synthetic
and do not constitute actual interface acceptance. The aggregate benchmark
now requires 67 tests across eleven suites and 18 planning trials.
The latest CI results must be reviewed independently. No auto-commit,
operational release or production execution is authorized; HOLD remains.

## ATGA-R 15 — native browser workspace benchmark

The native-browser harness generates only the repository-authored
deterministic workspace candidate against the exact clean source; it never
loads external model proposals. It starts the native solver/API in a
disposable temporary source tree on an ephemeral loopback port and launches
a separate Chromium instance through Playwright 1.57.0. The browser
sandbox must be enabled and the runner must be unprivileged. A failed
launch is a failed benchmark, not permission to disable sandboxing.

Seven scenarios are required:
- Native solver results, including exact fractions and zero-coefficient cases.
- Explicit rejection of unsupported equations.
- Keyboard navigation, submission, labeled input, live status and reset focus.
- Responsive layout at 320, 390 and 1280 CSS pixels.
- Ten-entry history limit, independent browser contexts, empty persistent
  storage and reload reset.
- Clear while a synthetic delayed response is pending, testing the actual
  client generation guard.
- Twelve native solve-to-render timing trials (median, nearest-rank p95,
  maximum and all samples).

Page requests are intercepted and limited to the exact local workspace
endpoints; service workers and downloads are disabled. This is browser
request interception, not OS-level network isolation. The trusted
deterministic workspace server itself runs on the host in a disposable
directory with a minimized environment. Use a reviewed, isolated,
nonproduction runner, not unreviewed model assets or arbitrary executable
paths. Browser/runtime and transitive dependency provenance remains an
independent acceptance requirement.

On a separately reviewed unprivileged Linux environment with Playwright
1.57.0 and Chromium installed:
```sh
python -m remetheon.research.atga_native_browser /path/to/reviewed-tru /path/to/clean-source --allow-reviewed-browser-run --output /private/atga-native-browser.json
```

The benchmark report identifies the source commit/tree, candidate and
campaign digest, browser version, case outcomes and measured samples.
No timing target or competitive comparison is asserted. The exact-source
candidate and campaign are reproduced after the run. Browser launch
failure produces a nonzero exit and no passing report. A failed case
produces FAIL and a nonzero exit.

The aggregate engineering benchmark now requires 71 tests across twelve
suites, including four browser-harness unit tests, plus 18 repeated
planning trials. The separate native-browser job requires the seven
actual browser scenarios and twelve interaction timing observations; they
are not included in the unit-test denominator. The release audit now
requires the named browser CI steps and supports a separately retained
candidate browser report via --browser-report and
--expected-browser-sha256. A consistent summary is not authenticated
runner evidence or proof of actual accepted release functionality.

This phase is limited to the deterministic workspace candidate, not an
already deployed interface. Automated accessibility smoke checks are not
WCAG conformance or independent accessibility review. Cross-browser and
assistive technology tests, actual accepted successor functionality,
independent privacy/security review and all remaining interface gates
are outstanding. Release remains HOLD.

## ATGA-R 16 — production release assurance infrastructure

See [ATGA security assurance](ATGA_SECURITY_ASSURANCE.md) for the
asymmetric Ed25519 receipt protocol and consolidated atga_production
assessment. The assessment combines six engineering observations, seven
external assurance requirements and ten topology-aware interface review
requirements. All remain independently evidenced; a complete set only
makes the release eligible for a final human decision, never authorized
for deployment. The aggregate benchmark now requires 77 tests across
thirteen suites, plus 18 deterministic planning trials and the separate
native browser benchmark. Real independent evidence, full native feature
implementation and acceptance, fresh CI results, and release governance
remain outstanding. The sixteen architectural stages have implementation
foundations, not sixteen production acceptance certificates. Release HOLD.
