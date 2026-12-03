# Certified mathematical transformation and research integration

This opt-in continuation of cross-domain discovery (#357) adds bounded
transformation paths and portable independently replayable evidence.
All states retain the same explicit variable universe, including unused
coordinates. A path may normalize CNF (duplicate and tautology removal),
recognize exact affine structure, then encode the affine rows back into
CNF. Nonaffine inputs and over-budget reencodings stay in CNF. The
deterministic planner does not claim cost optimality.

Every edge is reconstructed according to its declared rule, checked
for exact adjacency and compared on the full assignment universe.
Endpoint hybrid proofs are replayed and the original seed classification
is checked independently. This distinguishes consistent entailment,
countermodel and inconsistent seed. A SHA-256 digest detects accidental
corruption; a recomputed digest cannot substitute for semantic replay.
The bundle is data, not executable code or an authenticated provenance
attestation.

Export does not admit lemmas. Explicit replay_and_admit imports only
the endpoint SAT/RUP decision through the existing immutable Knowledge
API; the chain and original-seed result remain in the portable bundle.
Quarantine still applies to stored records. Historical proof validity
does not imply current availability. No automatic repair or mutation
of existing dependency records occurs.

## Formal scope

Four core Lean propositions cover even and odd two-bit parity CNF
encodings, pointwise model equivalence composition and entailment
transfer. A separate pinned manifest is used so the original Lean
registry hash and existing stored proof identities are not changed.
The new audit is explicitly invoked in CI; these claims are not
automatically added to the default persistent Lean registry. These
lemmas do not constitute a formal refinement proof of the Python
implementation, arbitrary-width encoding, or affine recognition.

```python
from remetheon.memory.certified_integration import (
    export_proof, verify_bundle, replay_and_admit, integrated_discovery,
)

cnf = [[1, -2], [-1, 2]]
goal = {"variables": ["x1", "x2"], "rhs": 0}
bundle = export_proof(knowledge, 2, cnf, goal)
assert verify_bundle(knowledge.registry, bundle)
lid = replay_and_admit(knowledge, bundle)
```

```sh
python -m unittest discover -s tests -p 'test_certified_integration.py' -v
python -m remetheon.memory.certified_integration_benchmark --output artifacts/discovery/certified-integration.json
python -m mathos.research.lean_first verify --registry docs/research/LEAN_TRANSFORM_CLAIMS.v1.json --output artifacts/discovery/lean-transform.json
```

Six test methods, six synthetic cases and 14 parity conjecture
evaluations are configured, including cross-database replay,
rehashed adversarial modifications and independent assignment
classification. The integration PR targets main and includes the
upstream feature branch accumulated since #350. It requires review
and CI before merging; no direct update to main is made.

Bounds: six variables, 128 input clauses, 768 input literal occurrences,
three transformation edges, 24 discovery candidates, two million
serialized bundle bytes, and existing checker budgets. Exponential
enumeration and proof construction remain; no scalable general
transformation planning, external holdout, universal mathematics,
speedup, originality or P versus NP conclusion is claimed.
