# Autonomous invariant agenda (R12 / R25)

InvariantAgenda integrates existing polynomial conservation discovery and
explicit invariant transport with native theorem-memory verification.
The caller supplies an ordered nonempty roster of rational polynomial maps
and a list of directed bridge contracts. For each map, a discovery lane
advances one monomial in the existing durable conservation search; a
harvest lane independently checks and imports one discovered candidate.
For each bridge, a transfer lane reads the next source candidate and checks
the exact intertwining identity and target conservation law. Each map has
a proof lane that submits an exact rational ring goal to pinned Mathlib
and freshly replays the native theorem record.

```python
from fractions import Fraction
from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map
from mathos.research.invariant_transport import bridge
from mathos.research.invariant_agenda import InvariantAgenda

G = polynomial_map(1, [_encode({(1,): Fraction(-1)})])
F = polynomial_map(2, [_encode({(1,0): Fraction(-1)}),
                      _encode({(0,1): Fraction(1)})])
H = bridge(2, 1, [_encode({(1,1): Fraction(1)})])
edges = [{"source": _digest(G), "target": _digest(F), "bridge": H}]
m = TheoremMemory("research.sqlite")
try:
    a = InvariantAgenda(m, [G, F], edges)
    for event in a.run(rounds=14, work_cap=100000, check_cap=10):
        print(event)
    print(a.snapshot())
    for item in a.candidates(_digest(F)):
        print(item)
finally:
    m.close()
```

Each turn uses one shared scoped resource grant. Nested calls consume
the same outer allowance; a zero checker grant leaves discovery and
transfer available. The durable roster cursor advances before dispatch.
Each harvest/transfer cursor advances atomically with candidate insertion;
if discovery committed before an interruption, a future harvest resumes
from its previous cursor. Candidate identity deduplication is exact, not
algebraic independence or scalar-equivalence checking. The first origin
is retained; duplicate discovery and transport routes are not counted as
new candidate records. Failed or constant bridges consume the corresponding
transfer entry; a denied work grant leaves it available for retry. Deferred
proof jobs rotate to the back of the existing pending queue by last-turn
order. An oversized harvest/transfer item may block later entries in its
lane until the operator grants sufficient work, but not other lanes.

Use the same ordered roster and database to resume. The underlying
conservation checkpoints are shared with other trusted uses of that
search; do not run concurrent writers. Candidate rows and historical
proved counts are not current evidence. Call replay(system_id,
candidate_id, work_cap=..., check_cap=...) to regenerate the exact goal
and freshly verify the native proof, including quarantine. Transferred
target proofs are independently admitted: origin is informational, not
a formal source-proof dependency. A source withdrawal does not invalidate
a genuinely independent target proof. Use the invariant transport
bundle interface separately if source/bridge proof dependencies are required.

The agenda does not automatically invent new systems or bridges, invoke
the generalized structural type inference layer (its current fragment
does not cover the rational ring expressions), schedule external solvers,
or execute in the background. It is an autonomous scheduler over this
specific mathematical fragment, not unrestricted theorem discovery.
There is no fixed mathematical degree or lifetime limit, but each
dispatch needs sufficient resources and no guarantee of eventual
discovery, proof, termination or scalability is asserted. SQLite and
instrumented grants do not fully bound CPU, wall time or memory.

```sh
python -m unittest discover -s tests -p 'test_invariant_agenda.py' -v
```

The tests exercise restart between discovery and harvest, exact transfer,
deduplication, invalid bridge handling, deferred proof rotation and
optional actual Mathlib proof replay and quarantine. R12 and R25
remain partial; execution and acceptance review are pending.
