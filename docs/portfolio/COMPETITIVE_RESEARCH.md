# Competitive research integration

This opt-in milestone connects learned proof proposals, independent benchmark
inventory accounting, automatic retrieval of explicit stored implications,
authenticated worker exchanges and a local REMETHEON status dashboard.
It does not establish benchmark superiority or solve a new theorem.

## Learned proof proposals

Use an operator-selected OpenAI-compatible chat-completions endpoint. Configure
MATHOS_PROVER_ENDPOINT (complete HTTPS URL), MATHOS_PROVER_MODEL (prefer an
immutable model version), MATHOS_PROVER_API_KEY (if required), and optional
MATHOS_PROVER_TIMEOUT (seconds). Never commit credentials. The external policy
is disabled by default. The exact formal goal and structured graph are sent
to the provider, so use only appropriately shareable goals. No raw generated
Lean source or arbitrary tactics are executed. The response must be a reviewed
strategy or closed UMIR term, bound to the request identity. A successful proof
is admitted and freshly replayed through the pinned kernel. Failure is unresolved.

Example for a curator-provided corpus:

    python -m mathos.research.theorem_benchmark_cli digest corpus.json
    python -m mathos.research.theorem_benchmark_cli run corpus.json results.json \
      --digest FROZEN_DIGEST --actions 20 --timeout 60 \
      --mathlib-root /trusted/mathlib4 --policy fixed_tactics --policy external_proposer
    python -m mathos.research.theorem_benchmark_cli verify corpus.json results.json \
      --digest FROZEN_DIGEST --timeout 60 --mathlib-root /trusted/mathlib4

The verifier needs no external model credentials. Model identifiers, timing and
provider claims are self-reported provenance; proof content and exact case
coverage are replayed. Action budgets are equal counts, not equal wall time,
tokens, model compute or search effort. Use research_review.run_trial for a
whole-trial POSIX wall limit, and independent container/cgroup resource controls.
HTTPS timeout is a socket-operation timeout, not an absolute trial deadline.

## MiniF2F, ProofNet, PutnamBench: external inventory audit

For each dataset, an independent curator should supply the exact revision,
source URL and complete test-symbol inventory, plus a reviewed mapping to
UMIR goals. The current UMIR vocabulary cannot represent every native Lean
benchmark problem. Do not silently omit unsupported cases or advertise a
subset as the official full benchmark. The inventory JSON has keys
version (external-benchmark-inventory/v1), dataset, revision, url, test_symbols.
Run:

    python -m mathos.research.theorem_benchmark_cli coverage inventory.json corpus.json

This identifies missing, duplicated, unexpected and foreign test cases and binds
both digests. It is not a proof of semantic fidelity or independence. No official
full benchmark corpus or published learned-prover result is included. Freeze
the exact mapping before execution and independently review the statement
translation and contamination risks. Use existing review_packet for evidence
handoff; do not confuse a generated packet with peer review.

## Automatic stored implication retrieval

discover_stored_bridges(memory, facts, profile=..., scan_budget=..., budget=...)
searches the indexed outer-arrow records for explicit proof terms. It skips
unavailable/quarantined rules and composes matching premises with fresh Lean
replay and retained dependencies. The caller still provides facts and budgets.
It does not invent arbitrary new domain bridges or prove that gap completion
implies a Millennium claim.

## Authenticated worker exchange

Each worker should have a distinct random 32-byte or longer pre-shared key,
provisioned outside the repository. Export it as MATHOS_WORKER_KEY in hex on
the central issuer and that worker. Use a trusted transfer mechanism such
as mutually authenticated TLS or SSH. The signed request and signed response
are domain-separated and bound to worker identity, nonce, task and expiry.
Central acceptance consumes the nonce atomically before proof import and
replays proof evidence. Failure after nonce consumption requires reissuing
the job. No key sharing between workers, live distributed service, automatic
lease renewal, key rotation infrastructure or network confidentiality is claimed.

    python -m mathos.research.research_acceleration_cli --db central.sqlite signed-request --worker w1 JOB request.json
    python -m mathos.research.research_acceleration_cli --db worker.sqlite signed-solve --worker w1 request.json response.json --actions 20
    python -m mathos.research.research_acceleration_cli --db central.sqlite signed-accept --worker w1 request.json response.json

Add --mathlib-root and --lean before the subcommand when applicable.
Existing unsigned file commands remain available for trusted local workflows.

## Local REMETHEON workbench

    python -m mathos.research.local_workbench --db central.sqlite --port 8765

Open http://127.0.0.1:8765 in the same machine's browser. The dashboard reads the
actual database in read-only mode and exposes counts, not proof contents.
It is loopback-only; do not forward the port publicly. Counts are inventory,
not fresh kernel verification or solved gaps. This does not connect or deploy
the existing hosted private workbench.

## Verification and remaining work

Run python -m unittest discover -s tests -p 'test_competitive_research.py' -v.
With pinned Lean available set MATHOS_TEST_LEAN=1 for actual kernel tests.
CI also covers the existing research acceleration and theorem benchmark tests.
No real learned-model endpoint was exercised in this implementation; the
kernel regression uses a deterministic test proposer.

Full Python-to-Lean semantic refinement, native benchmark coverage,
automatically invented cross-domain lemmas/invariants, stable integration of
diverged branches, external scientific review, and authenticated production
multi-host deployment remain separate milestones. CI must be green before
the feature is merged.
