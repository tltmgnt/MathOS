# Kernel-bound complete parameter partitions

This milestone combines the guarded implicit root strategies of
KERNEL_IMPLICIT_ROOT_STRATEGIES.md into a single complete classification
of a proposed parameter space. CAD can propose the regions; it is not
a trusted source of the final theorem.

## Exact classification

For a rational polynomial DNF body and an arbitrary finite ordered
real quantifier suffix Q(x), provide rational polynomial guard
polynomials and positive and negative DNF region lists P and N.
Each individual conjunction is a region. The task manifest contains:

* A coverage implication from True to the disjunction of every region.
* A disjointness refutation for every pair of distinct regions,
  including pairs assigned the same truth value.
* One independent guarded algebraic strategy for every positive region
  and one counterstrategy for every negative region.

Coverage and disjointness use the existing rational preordering
implication translator. Each region strategy uses the existing
implicit-root translator, with its prefix totality and terminal
proofs. The recipe binds each task's result to its original exact
game, region and truth label. A different problem's valid certificate
is not interchangeable.

The generated Lean theorem universally quantifies the free parameters
and proves the conjunction of:

    Q(x) iff P(x)
    not Q(x) iff N(x)
    P(x) or N(x)
    not (C_i(x) and C_j(x)) for every i<j.

The last conjunct is repeated for every distinct region pair.
Local generated theorems independently establish all premises, then
propositional reasoning assembles them. The exact UMIR graph contains
the original quantified suffix, both quantifier-free descriptions and
all pairwise disjointness conditions. The parameter_partition recipe
requires the pinned Mathlib kernel and transitive axiom audit before
theorem-memory admission; portable replay regenerates the same proof.
This is a sufficient proof-producing fragment, not a general formal
proof of CAD correctness.

## Automatic proposals and durable synthesis

from_cad uses replayed parameter CAD to propose a complete list of
positive and negative clauses. It labels its evidence
domain_replayed_not_kernel. No CAD truth flag is used as a proof.
The same classification engine accepts manually proposed partitions.

PartitionSearch binds a SQLite database to the exact versioned
problem and deterministic task manifest. It advances one event
from the least-advanced pending task at a time. Completed proof
results persist and do not need another synthesis search after
reopening. Incomplete search iterators retain a durable cursor
and hash chain of events: reopening reconstructs their deterministic
prefix and checks the hash before continuing. The in-process cache
avoids prefix reconstruction during uninterrupted execution.
This is per-task durable search progress, not serialization of
all internal Gram and candidate enumeration states. Replaying a
long interrupted iterator may be expensive. Each transaction
commits one event; a failed transaction drops its live iterator.
The database is intended for a single coordinator, not distributed
lease-based workers.

A validated external result can be submitted for a task; completed
results are immutable. The entire recipe is independently translated
again before it is returned. A completed database is only
ready_for_replay, not a kernel theorem. A finite exhausted or
interrupted search does not prove a negative statement.

The quick refutation heuristic now recognizes weighted monomial
square identities involving an inverse equation and a polynomial
equality. For example, if x<0, y^2=x and t>=0 with -xt=1, the identity

    -1 = t*y^2 + (-x*t-1) - t*(y^2-x)

is an exact preordering refutation. The heuristic checks the full
identity and falls back to the previous unbounded rational hierarchy
when no simple pattern matches.

## Example: square-root classification

```python
from remetheon.memory import kernel_parameter_partitions as c
from remetheon.memory.theorem_memory import TheoremMemory

data = dict(
    free=1, quantifiers=["exists"],
    polynomials=[[{"powers":[0,2],"coefficient":"1"},
                  {"powers":[1,0],"coefficient":"-1"}]],
    formula=[[[0,"="]]],
    guards=[[{"powers":[1],"coefficient":"1"}]],
    positive=[[[0,">="]]], negative=[[[0,"<"]]])
job = c.PartitionSearch("partition.sqlite",data)
while job.progress()["status"] == "in_progress":
    job.step()
recipe = job.certificate()
memory = TheoremMemory("theorems.sqlite",mathlib_root="/trusted/mathlib4")
rid = c.admit(memory,recipe)
assert memory.replay(rid)["evidence"]["status"] == "kernel_checked"
memory.close()
job.close()
```

The exact theorem classifies existence of a real square root as
equivalent to nonnegativity, and nonexistence as equivalent to
strict negativity, with coverage and disjointness.

## Predecessor correction and verification

PR #465 passed its five ordinary regressions but failed its first
actual-kernel integration run: rewriting the target identity on
both sides could rewrite a constant target occurring inside the
nonnegative sum. The shared preordering generator now uses an
explicit calc chain, then simplifies the ideal terms in a separate
equality. The correction was submitted to #465 and this branch.
Successful replay of that fix is still required.

Six ordinary regression methods cover exact classification binding,
all region pairs, incomplete coverage, durable restart and external
submission, cursor tampering, CAD proposals, automatic completion
and deferred admission. One actual-kernel integration test checks
the full square-root classification and portable theorem replay.
An independent pinned CI job runs both phases.

```sh
python -m unittest discover -s tests -p 'test_kernel_parameter_partitions.py' -v
MATHOS_MATHLIB_ROOT=/trusted/mathlib4 python -m unittest discover -s tests -p 'test_kernel_parameter_partitions.py' -v
```

No fixed application-level region count, quantifier length, degree
or candidate height ceiling is introduced. Pairwise disjointness
requires quadratically many tasks, candidate discovery may not
terminate, and finite storage, arithmetic and kernel resources remain.
New CI is pending. General CAD-to-Lean completeness, canonical
algebraic root functions, fine-grained serialized synthesis
continuations and continuum PDE formalization remain outstanding.
No Millennium Prize solution is claimed.
