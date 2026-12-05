# MathOS × Mathlib: expandable theorem-library profile

The general theorem foundation from #361 is integrated into this main-targeted
change because that PR was merged into its feature-branch base, not main.
This profile extends its data-only UMIR contract to a pinned Mathlib environment.

## Setup and replay

Use Lean 4.14.0 and the exact Mathlib 4.14.0 commit:

```sh
git clone --depth 1 --branch v4.14.0 https://github.com/leanprover-community/mathlib4.git /path/to/mathlib4
git -C /path/to/mathlib4 rev-parse HEAD
# Expected: 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84
(cd /path/to/mathlib4 && lake exe cache get)
MATHOS_MATHLIB_ROOT=/path/to/mathlib4 python -m unittest discover -s tests -p 'test_mathlib_adapter.py' -v
```

The runtime checks the repository root, exact commit, tracked worktree
cleanliness, Lean version and toolchain. It records the dependency manifest
digest and checks the environment again after replay. Use trusted executables,
source and built dependencies; these checks are not a supply-chain attestation
or an isolation boundary for untrusted binaries or Lake projects.

```python
from remetheon.memory.mathlib_adapter import check

# Every real number equals itself; no finite-domain enumeration.
goal = {"nodes": [
    {"op": "const", "name": "Real"},
    {"op": "var", "binder": 0},
    {"op": "eq", "left": 1, "right": 1},
    {"op": "forall", "binder": 0, "domain": 0, "body": 2},
], "root": 3}
result = check(goal, mathlib_root="/path/to/mathlib4",
               strategy="intro_reflexivity")
print(result["status"])
```

The reviewed symbol vocabulary includes real, rational and complex numbers,
sets, polynomials, matrices, algebraic maps, topology and measure-theory
names. Presence in the vocabulary is not a demonstrated domain engine.
The kernel determines types and checks proofs. An explicit proof-term graph
can instantiate an approved library theorem such as add_comm; alternatively,
reviewed tactics include ring, linarith, nlinarith, norm_num and exact?.
Each successful result binds the exact structured goal, profile, generated
source digest and axiom audit. No raw source or arbitrary imports are accepted.

The profile permits standard Lean axioms according to the existing
lean_first policy; sorryAx and unapproved axioms are rejected.
An unavailable environment, timeout or failed tactic does not refute a goal.
No fixed application-level expression or candidate count is introduced;
Lean's own resource limits and finite memory still apply.

## Verification and roadmap

CI exercises both Init and Mathlib contracts, including direct theorem reuse
and symbolic proof attempts over real, rational and complex numbers, and
wrong-proof rejection. Execution must be confirmed on the new PR. The
reviewed vocabulary and tactic catalog are extensible but not the whole of
Mathlib, and no theorem is automatically admitted to persistent memory.
Indexed verified theorem retrieval, dependency-aware proof reuse, recursive
decomposition and independent advanced evaluation are subsequent milestones.
No mathematical novelty or Millennium Prize solution is asserted.
