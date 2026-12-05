# Adaptive global regularity criteria and continuation strategy search

This milestone connects the existing periodic Navier–Stokes research
engines through replayed proof obligations and a persistent fair search.
It searches for sufficient continuation and global small-data criteria;
it is not a decision procedure for arbitrary-data regularity.

## Goal and assurance

A search is configured with exact finite Fourier initial data,
positive rational viscosity, integer Wiener order s>=1, a positive
rational base step, and either a finite positive target time or a
global goal (horizon=None). Every admitted prefix is replayed from
the original initial data by NS_CONTINUATION.md, propagating the
endpoint uncertainty of each successful slab into the next one.
A finite prefix is not evidence beyond its covered endpoint.

The initial mean-zero data are first tested by the critical-space
criterion M=X_-1(u0)<nu/9. A replayed successful test gives the
documented global critical small-data conclusion. At each accepted
prefix the endpoint Wiener majorant M is the nominal endpoint norm
plus its checked uncertainty. For mean-zero original data, the
existing exponentially weighted global fixed-point tail can be
attached when its inequalities hold. In particular if M<nu/72,
choose radius

    B=nu/72+M.

Then B<nu/36 and, for K=18/nu,

    M+K B^2 <= B,    2 K B < 1.

The selector checks the actual earlier global tail certificate;
it does not substitute the nominal endpoint for the unknown exact
state. Mean-zero conservation is inherited from the equation.
Nonzero-mean data still admit finite continuation search; this
version does not transform them by a Galilean change of coordinates.

The statuses global_critical and global_wiener mean a sufficient
global criterion was met, with the documented analytic dependencies
of NS_CRITICAL.md and NS_CONTINUATION.md. finite_target means the
requested horizon was covered without asserting global regularity.
prefix_only means the requested conclusion remains unresolved.
These arithmetic replays are not complete Lean PDE refinements.

## Fair enumeration and persistence

For a prefix with covered time t and incoming error e, let
T0 be the base step (clipped to the remaining finite target).
Enumerate all triples of natural numbers (degree, shrink, radius
index) by invertible Cantor pairing; map the radius index bijectively
onto the signed integers r. Candidate parameters are

    T = T0 / 4^shrink
    H = 6 max(1,T0/nu) / 2^shrink
    R = 2 e + (nu/100) 2^r.

The rational H satisfies H^2 nu>=36 T. The approximation is the
full Fourier Taylor polynomial of the chosen degree about the
nominal endpoint. Each candidate is checked by the robust slab
engine. An unsuccessful sufficient condition is deferred, not
interpreted as a counterexample or a singularity.

Each admitted prefix has its own infinite candidate stream.
A SQLite FIFO queue takes one candidate from one prefix, appends
the next candidate for that prefix, and appends the newly admitted
child if it has not met the goal. Every job with finitely many jobs
ahead of it is eventually processed if each individual evaluation
terminates and the search keeps running. Thus extending one promising
branch cannot permanently starve other branches. The search does
not claim completeness for every regular solution: the particular
Taylor proposals, rational radii and dyadic time subdivision may
fail to reach a target, and no lower bound on accumulated time is
asserted. There is no fixed application-level depth, candidate
count, degree or shrinkage ceiling. Finite CPU, memory, disk,
SQLite row identifiers and coefficient size remain constraints.

```python
from mathos.research import navier_stokes_strategy as a
u = [{"k":[0,0,0],"j":0,"u":[["1/100",0],[0,0],[0,0]]}]
search = a.Search("research.sqlite",u,1,order=1,
                  horizon="1/16",base_step="1/16")
try:
    for event in search.run(attempts=10):
        print(event["status"],event["result"]["status"])
    result = search.result()
    assert a.verify(u,1,1,result["steps"],result,
                    horizon="1/16",base_step="1/16")
finally:
    search.close()
```

The optional caller budget is a pause, not a proof bound. Without
it run() is a lazy stream that may never terminate. Reopening the
database with the same configuration resumes the queued search.
Each attempt is transactional: an interrupted transaction leaves
the job available for retry. The checkpoint is local and untrusted;
it may influence which proposals are explored, but result() and
the standalone verifier replay the entire selected prefix. There
is no claim of parallel execution, distributed lease scheduling or
a background process.

## Integrated finite-prefix diagnostics

The diagnostics entry point independently replays a supplied chain
and composes the existing engines for the actual successful prefix:

- finite-interval Serrin and vorticity integral majorants;
- zero-mean periodic pressure reconstruction and uncertainty;
- signed integrated spectral flux intervals for requested cutoffs;
- relative energy and weak–strong uniqueness comparison;
- mean-zero high-critical-tail bounds and associated conditional
  concentration estimates.

These remain finite-interval evidence. In particular no observed
tail decay, pressure estimate or flux sign is promoted to a future
invariant bound, and an unsuccessful candidate does not establish
loss of regularity. The unresolved global obligation is explicitly
retained unless a sufficient global route is replayed.

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_strategy.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSStrategy.lean
```

Six regression cases cover initial critical criteria, exact candidate
enumeration with large indices, persistent configuration matching,
finite target replay, fair branching after a pause, failed-slab
diagnostics, invalid inputs and tampering. Five scoped Lean contracts
cover shrinkage admissibility, the chosen global radius inequalities,
positive progress and no horizon overshoot. CI confirmation is
required. The full search fairness, fixed-point argument and PDE
refinement are not proved in Lean by this module.

Arbitrary-data global regularity, general Euclidean data, independent
proof discovery of new analytic criteria and complete formal PDE
verification remain outstanding. No Millennium Prize solution is
claimed.
