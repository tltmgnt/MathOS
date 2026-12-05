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
