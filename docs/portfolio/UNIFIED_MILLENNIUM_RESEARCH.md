# Unified Millennium research frontier

This layer integrates the seven initial specialized engines and the
existing pinned Lean/Mathlib theorem queue into one local coordinator.
It routes reviewed operations by exact, versioned JSON
contracts, not arbitrary natural-language theorem interpretation.

## Submit a task

Create request.json:

```json
{"version":"domain-obligation/v1","operation":"prime.count","domain":"riemann","arguments":{"n":100}}
```

Run from the repository root:

```sh
python -m mathos.research.unified_cli --queue research.sqlite catalog
python -m mathos.research.unified_cli --queue research.sqlite submit request.json
python -m mathos.research.unified_cli --queue research.sqlite worker domain --name a --watch
python -m mathos.research.unified_cli --queue research.sqlite worker domain --name b --watch
python -m mathos.research.unified_cli --queue research.sqlite verify domain --watch --expand
```

Use the task ID printed by submit with status domain ID. The verifier
prints an evidence ID only after central replay. Expand an evidence ID
with the expand command, and retry deferred, rejected or inconclusive
jobs with retry domain ID. Watch processes run until interrupted.
Without watch they exit when no work is ready.

The Python request(operation,arguments) helper automatically selects
the domain and validates the exact argument keys. All argument values
must be JSON data without floats. Mathematical input validation is
performed by the selected engine at execution and replay.

## Audit a periodic continuation route

Submit this obligation through the same queue and replay workflow:

```json
{"version":"domain-obligation/v1","operation":"fluid.continuation_audit","domain":"navier_stokes","arguments":{"initial":[{"k":[-1,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]},{"k":[1,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]}],"viscosity":1,"order":2,"radius":"1/100","data_scope":"supplied_initial"}}
```

The certificate records the infinite-horizon target, exact constants, dependencies
and first open step. Change only `data_scope` to `arbitrary_mean_zero` to
withdraw the example-specific norm bound. Replay then leaves `initial_norm`
open: a fixed M calculated from the example does not bound all smooth data.
This audits the time-zero small-data route under the analytic assumptions in
[NS_CONTINUATION.md](NS_CONTINUATION.md). Both runs leave arbitrary-data
global regularity open.

For a finite chain followed by decay, submit `fluid.chain_tail_audit`
with `initial`, `viscosity`, `order`, `steps` (the continuation engine's slab list),
and `radius` (the tail ball). Inspect `chain.covered_until` for the certified
finite prefix. A failed slab identifies its zero-based index and failed
inequality. After a complete chain, the tail norm includes endpoint
uncertainty. Only a certified infinite tail receives a `tail_start`.
All conclusions concern the supplied initial field.

## Assurance boundary

Domain workers stage candidates, not trusted results. The coordinator
replays them against the exact obligation, checks route-specific
parameters, hashes accepted evidence, and persists a separate
domain-evidence record. A subsequent status/read replays it again.
A quarantined result is not usable. The assurance field is always
domain_replayed_not_kernel. Inconclusive but replay-valid evidence
is not a solved claim. Missing or failed certificates are rejected
or deferred, never a refutation. Some checkers share arithmetic
with their producers and depend on documented classical theorems.

Formal theorem envelopes have version theorem-obligation/v1 and exact
fields graph, profile, method, work_budget. The theorem_request helper
constructs them. These are delegated to the existing leased theorem
queue. Use worker theorem and verify theorem with --memory pointing
to distinct worker scratch and central theorem databases, and
--mathlib-root for Mathlib. A proof is admitted only via the existing
pinned kernel and exact dependency replay. Domain observations never
become formal axioms or theorem-memory records.

## Reviewed cross-domain frontier

Replayed topology manifold/sphere evidence can enqueue rational
simplicial cohomology of the same triangulation. Replayed ANF
comparison can enqueue an independent SAT/RUP comparison. A valid
inconclusive zeta point enclosure can enqueue a higher precision,
larger term count enclosure. These are research follow-ups, not
logical theorem dependencies; each child independently replays.
IDs deduplicate repeated expansion and provenance edges persist.
The CLI expand option is opt-in because refinement can continue
indefinitely and SAT may be costly. If a verifier crashes after
admission but before expansion, invoke expand on the admitted
evidence ID. The framework does not invent arbitrary conjectures,
transfer unformalized facts into Lean or learn new mathematical
strategies beyond the existing adaptive theorem-search layer.

## Evaluation

```sh
python -m mathos.research.domain_evaluation external-corpus.jsonl
python -m unittest discover -s tests -p 'test_unified_research.py' -v
MATHOS_TEST_LEAN=1 python -m unittest discover -s tests -p 'test_unified_research.py' -v
```

Each JSONL row contains an obligation and expected observation.
The evaluator streams matched, mismatch or unresolved outcomes
with elapsed time. It rejects duplicate obligations and does not
tune routes from expectations. Independence of the corpus is the
caller's responsibility; bundled tests are authored integration
fixtures, not independent held-out evidence. No advanced theorem
benchmark or research performance claim is made.

The coordinator has no fixed application-level job count or
frontier depth. SQLite local disk, trusted worker processes,
caller-selected lease duration, explicit renewal, finite RAM and
CPU, Python JSON/large-integer limits, and potentially exponential
engines remain practical constraints. Domain candidates are
materialized rather than streamed; the theorem queue retains its
existing dependency-first streaming interface. A single central
verifier is recommended. This is not an authenticated distributed
cluster. No six-open-problem solution or general mathematical
discovery guarantee is claimed.
