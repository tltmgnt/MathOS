# Verified knowledge integration (scoped prototype)

This opt-in layer extends PR #344 without replacing its store or existing solvers.
The fixed registry recognizes RUP/SAT, guarded Hall UNSAT templates and finite
GF(2) entailments. Version IDs are part of canonical statements. Exact XOR
reuse ignores display IDs but preserves axiom order for certificate replay.
The XOR certificate includes a satisfying assignment to the axioms to reject
vacuous discoveries, plus a refutation of the negated conclusion.

```python
from remetheon.memory.knowledge import Knowledge, benchmark_xor

k = Knowledge("research.db")
p = {"id": "example", "axioms": [
    {"variables": ["a", "b"], "rhs": 0},
    {"variables": ["b", "c"], "rhs": 1}],
    "conclusion": {"variables": ["a", "c"], "rhs": 1}}
try:
    print(k.prove_xor(p))  # cold proof and admission
    print(k.prove_xor(p))  # replayed hit; no proof search
    print(benchmark_xor(k, [p, p]))
finally:
    k.close()
```

For Hall, call remember_hall(n, clauses, certificate) after a certified
contradiction and pass the resulting ID to solve_hall(n, target, [id]).
The existing bounded library router searches for embeddings, checks target
guards, and falls back to its existing cold solver. Registry replay does not
count toward the router's work_steps or time allowance; those metrics remain
router-local. discover_xor enumerates bounded candidate consequences and
records checked results. Countermodels and inconsistent axiom systems are
not stored as discoveries.

Every lookup checks statement/certificate hashes, current checker version,
family, proof and provenance closure. Cycles, stale records and invalid
dependents are excluded from the new read view; unavailable() is diagnostic.
The legacy API and raw SQLite writes remain outside this trust boundary.
No automatic deletion, migration or durable revocation is provided. Rebuild
in a fresh database for stale or corrupted records. The fixed registry does
not execute user-provided checker code. The prototype assumes a trusted local
database and a single writer; it is not an authenticated or concurrent store.

Benchmark metrics count cold proof-search calls avoided, not end-to-end
latency or complexity improvement. Exact repeated inputs are not held-out
families. Registry integration does not establish general autonomous
mathematical discovery, Lean proof integration, external scientific
replication, production readiness or a resolution of P versus NP.
