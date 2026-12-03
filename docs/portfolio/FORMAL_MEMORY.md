# Formal proof memory and lifecycle (scoped)

This layer connects the existing trusted Lean-first claim registry to Knowledge.
It accepts only the exact registered propositions, currently SAT1_LENGTH and
SAT1_SUPPORT. A stored Lean certificate is replayed against the pinned Lean
4.14.0 kernel gate, exact proposition witness and transitive axiom audit.
Stored data never supplies executable Lean source or an executable path.
The statement binds registry and source SHA-256; evidence records the generated
audit source SHA-256, toolchain and axiom audit. These are **source hashes,
not canonical elaborated proof-term hashes**. The trusted checkout, installed
toolchain and their execution environment remain within the trust boundary.

```python
from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lean_bridge import remember_registered
from remetheon.memory.lifecycle import revalidate, quarantine, rebuild

k = Knowledge("research.db")
try:
    lemma = remember_registered(k, "SAT1_LENGTH")
    print(k.lookup(lemma))
    print(revalidate(k))  # invoke after checker upgrades or before a release
    # quarantine(k, lemma, "operator_revoked")
    # rebuild(k, "fresh.db")  # destination must not exist
finally:
    k.close()
```

Quarantine tombstones persist across restarts, are checked on every Knowledge
lookup (including dependencies) and block re-admission. Explicit revalidation
persists all replay failures and blocked dependents; unavailable Lean is not
proof of falsity. There is no automatic restoration or scheduled execution.
Rebuild copies only currently replayable records, preserves tombstones and
skipped IDs, and does not rewrite statements or migrate unknown checker
versions. A new checker format requires a separately reviewed migration.
The legacy MathMemory API/export and direct database access do not enforce
quarantine. Do not use them as a trusted retrieval path. Single trusted writer,
bounded 1000-record lifecycle scans, no global wall-clock guarantee.

The tests include a real pinned-toolchain replay in CI. This is not general
Lean theorem discovery, canonical proof-term hashing, external validation,
held-out-family benchmarking, production readiness or a P versus NP claim.
