# Rust replication parity registry

This registry tracks **behavioral parity**, not a file-by-file rewrite. A capability can be
implemented in Rust while still lacking schema compatibility, edge-case equivalence, or
cross-language acceptance evidence.

## Validate locally

From the repository root:

```sh
python rust/parity/validate_registry.py --root .
```

The validator uses only the Python standard library. It checks required metadata, unique
capability IDs, valid migration states and priorities, referenced source/test paths,
dependency references, and acyclic dependencies. It deliberately does not mark a capability
as verified just because the validator succeeds.

## Required evidence to claim parity

A capability may transition to `parity_verified` only after its acceptance criteria are met,
cross-language tests are checked in, and `acceptance_evidence` points to a durable artifact
or test report. A passing Rust unit test alone is not Python/Rust parity evidence.

## Workflow for adding a capability

1. Add a stable ID and actual Python/Rust paths.
2. Add dependency IDs; dependencies must form a DAG.
3. Start at `not_inventoried` or `inventoried`.
4. Freeze public schemas and error/result semantics before implementation.
5. Add differential fixtures and tests.
6. Record evidence and only then set `parity_verified`.

Registry validation is an inventory integrity check, not a correctness proof or a complete
repository inventory. Update it as the source tree is inspected and migration decisions are
reviewed.

## Current roadmap checkpoint

- **P0 / math engine:** Python contract alignment, shared golden vectors, and seeded Python-driven CLI differential harness are merged. Rust now uses arbitrary-precision `BigInt`; the large-integer regression and differential workflow pass on the merge commit. Status remains `differential_tests_pending` until broader grammar coverage and complete acceptance evidence are established.
- **P0 / canonical contracts, model adapter, manifest:** inventoried; contract fixtures and executable parity evidence are still missing. **Digest:** three shared canonical JSON fixtures and a Python-driven Rust CLI differential gate are added. The initial fixture hashes were incorrect and have been recomputed from Python's exact `json.dumps(..., sort_keys=True, separators=(',', ':'), ensure_ascii=False)` bytes. Coverage is fixture-scoped (including one ordinary decimal float and the u64 maximum); broader float formatting and out-of-range integer parity remain unproven.
- **P0 / EFO and memory ledger:** Rust port work is underway; cross-language round-trip, tamper, persistence, and recovery fixtures remain required.
- **P1 / research discovery, formal verification, ATGA-R, domain engines:** inventory exists; Rust capability mapping and port/retain decisions are the next stage.
- **P2 / CLI, workflows, integrations:** partial Rust CLI exists; public command/error/output compatibility and integration boundaries need systematic inventory.

Roadmap percentages are intentionally not inferred from source-file counts. A capability advances only when its registry state and acceptance evidence support it; currently no capability is marked `parity_verified`.
