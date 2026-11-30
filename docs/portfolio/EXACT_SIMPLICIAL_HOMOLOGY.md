# Exact finite simplicial homology and persistent invariants

This computational laboratory complements the symbolic chain-complex
and boundary quotient branch. It handles finite abstract simplicial
complexes, with canonical nonnegative integer vertex labels and ordinary,
unreduced homology over the field F2. No numerical approximation is used.

## Boundary and rank certificates

The input is a family of facets. Every nonempty subface is included,
duplicates are removed, and faces are ordered by dimension and vertex
tuple. An empty complex is allowed. A complete supplied complex must
already be canonical and downward closed.

The oriented integral boundary of [v0,...,vn] is the alternating sum of
the n+1 faces obtained by deleting one vertex. The checker independently
composes these sparse integer boundaries and requires exact cancellation.
Mod-two reductions use integer bit masks representing binary columns.

Each elimination certificate records reduced columns, original-column
combination masks, and the indices of earlier pivot columns used.
The verifier replays every XOR, requires distinct leading rows and
checks each combination against the original matrix. The change of
basis is unit triangular, hence invertible. The nonzero reduced
columns establish rank and zero columns give a kernel basis.

For each degree, the checker extends the image basis by kernel vectors
to obtain homology representatives and computes
beta_d = dim C_d - rank d_d - rank d_(d+1).
The transpose coboundary ranks independently give cohomology dimensions.
The alternating sums of simplex counts and Betti numbers must agree.
The representatives are bit masks relative to the canonical simplex
basis of that degree, not geometric embeddings.

## Filtered complexes

Input one integer birth value per simplex, including all faces. A face
may not be born later than its coface. The deterministic order is birth,
dimension, then lexicographic vertex order. Column elimination generates
persistence pairs and records their birth and death simplices.
An absent death means an essential class. Intervals are interpreted
as half-open [birth,death), with zero-length pairs retained as
certificate diagnostics. The checker recomputes pairs from the
verified reduction. Tests compare interval counts at each filtration
level with ordinary homology of the corresponding subcomplex.
Only the standard single-parameter finite filtration over F2 is covered.

## Simplicial maps

A supplied vertex map must send every simplex into a target simplex.
On binary chains, degenerate images are zero. The verifier checks
the chain-map equation on every source simplex. It does not claim
that a valid map is a homology equivalence.

## Durable exploration

```python
from mathos.memory.exact_simplicial_homology import TopologyLab

lab = TopologyLab("topology.sqlite")
try:
    rid = lab.submit([(0,1),(1,2),(0,2)])
    lab.step()
    assert lab.result(rid)["betti"] == [1,1]
    lab.expand()
finally:
    lab.close()
```

The SQLite queue deduplicates canonical inputs by content hash.
The cursor proposes complete simplices and their boundaries at increasing
vertex counts; explicit finite complexes and filtrations can also be
submitted. Expand and step are separate operations. Every stored result
is replayed on retrieval and bound to its original input hash. This
provides deterministic exact replay, not authentication of the database
or a cryptographic proof of provenance. The generator has no fixed
application-level dimension ceiling, but downward closure, bit matrices
and arithmetic can require exponential resources; single coordinator only.

## Verification boundary

Six regression methods cover standard complexes including the real
projective plane, exhaustive small binary rank comparisons, homology
representatives, cohomology dimensions, filtration prefixes, malformed
inputs, degenerate maps, restart and certificate tampering.
A dedicated Python CI job independently runs these checks. The
algorithm is not translated into Lean and its packets are not admitted
as kernel theorems. The signed square-zero check is integral arithmetic,
not integral homology. Torsion, arbitrary coefficient rings, cup
products, induced homology matrices, homotopy equivalences, spectral
sequences and general topological classification remain outstanding.
No new mathematical-literature theorem or Millennium Prize solution
is claimed.
