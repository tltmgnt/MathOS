# REMETHEON Rust companion

This workspace adds a Rust-native runtime beside the Python implementation. It does not replace Python, TECT-X, or Lean/Mathlib. The first Rust parity tranche implements the core deterministic linear-equation path, response contract, OpenAI Responses API adapter, JSON SHA-256 evidence fingerprints, and a fail-closed structural evidence-manifest audit.

## Build and test

Requires stable Rust (edition 2021):

```sh
cd rust
cargo test --workspace
cargo run -- math '2x + 5 = 13'
cargo run -- digest '{"claim":"example","version":1}'
cargo run -- audit ./evidence
OPENAI_API_KEY=... cargo run -- solve research 'Explain the conjecture and limitations'
```

Configure model with `REMETHEON_AI_MODEL` (fallback `MATHOS_AI_MODEL`, default `gpt-4.1-mini`). AI responses are marked `unverified`. The audit checks file hashes and declared roles only; it cannot establish mathematical truth, authenticity, reviewer independence, or external validation.

## EFO research records and falsification

The `efo` module ports the Python MathOS EFO v1 record, preregistered falsification-test, outcome, chain-validation and integrity-export contracts. Example APIs are exercised in integration tests. EFO remains research-only: record digests and valid chains attest structure and byte consistency, not source authenticity or scientific truth.

## Append-only research memory

The `memory` module stores typed research notes in a JSONL ledger. Each event includes an ordered sequence, prior-event digest, timestamp, optional evidence digests, and an integrity hash. Writes use a filesystem lock, append-only semantics, and sync to disk. Verification detects altered records and broken ordering. This is local plaintext persistence—not encryption, distributed concurrency, semantic search, or verification of the claims themselves.

CLI examples:

\`\`\`sh
cargo run -- memory-add ./memory.jsonl 2025-01-01T12:00:00Z '{"id":"note-1","title":"Observation","content":"Measured result...","tags":["lab"],"evidence_digests":[],"supersedes":null}'
cargo run -- memory-list ./memory.jsonl
\`\`\`

## Compatibility and scope

This is a real, testable Rust entry point, not a claim that every Python feature has been ported. The upstream repository contains a broad evolving research system (many workflows, domain agents, research modules, web apps, curriculum and Lean artifacts). Full feature parity requires module-by-module migration and golden tests against Python. Rust and Python remain side-by-side; Lean remains the authoritative formal proof checker where configured.


## EFO command-line round trip

The CLI can serialize a validated EFO chain to a portable JSON export and then verify its integrity and links:

```sh
cargo run -- efo-export records.json tests.json outcomes.json efo-export.json
cargo run -- efo-verify efo-export.json
```

The three input files are JSON arrays matching the Rust EFO v1 `EfoRecord`, `FalsificationTest`, and `TestOutcome` types. Export refuses invalid or disconnected chains. Verification reports structural integrity only; the output remains research-only and does not certify mathematical truth or external validation.


## EFO preregistration and outcome CLI

The CLI supports the lifecycle from a typed hypothesis record to a preregistered test and a typed outcome:

```sh
cargo run -- efo-register hypothesis.json score gt 2.0 2025-01-03T00:00:00Z 2025-01-05T00:00:00Z test.json
cargo run -- efo-evaluate test.json score 2025-01-05T00:00:00Z 2025-01-05T00:01:00Z dataset-a 3.0 outcome.json
# Use "unknown" instead of a numeric value for an inconclusive outcome.
```

The registration command requires an EFO hypothesis record; evaluation enforces the registered criterion and observation horizon. CLI integration tests exercise supported, falsified, and inconclusive results. These outputs are research-only and do not establish truth or source authenticity.


## Combined research bundle verification

Use `research-verify` to check the EFO export and evidence-manifest artifacts in one machine-readable report:

```sh
cargo run -- research-verify efo-export.json ./evidence-directory
```

The command reports EFO export integrity and evidence-manifest lineage separately, plus an overall structural status. It intentionally does not claim mathematical truth, source authenticity, or external validation.
