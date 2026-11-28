# Poincaré conjecture: geometric topology validation

This seventh initial Millennium-domain milestone builds on #375's
rational cohomology and the other mathematical research engines.
It validates closed connected finite abstract simplicial
3-manifolds, checks fundamental-group simplifications, and
certifies local PL-homeomorphism-preserving transformations.
Poincaré is an already-solved theorem; this is a validation engine
using the known theorem, not a reconstruction of Perelman's proof.

## Closed triangulations and known sphere recognition

```python
from itertools import combinations
from mathos.research.poincare_engine import (
    manifold, sphere_certificate, verify_sphere,
)
f = [list(t) for t in combinations(range(5),4)]
c = sphere_certificate(f)
assert c["manifold"]["f_vector"] == [5,10,10,5]
assert c["status"] == "sphere_via_known_poincare"
assert verify_sphere(f,c)
```

The input is a finite list of distinct tetrahedra on nonnegative
integer vertex labels. Their downward closure defines a pure
abstract simplicial complex, not a generalized triangulation
with face-pairing identifications. Every vertex link is built
explicitly. The verifier checks link connectivity, exactly two
triangles per edge, a connected cycle at every link vertex,
and Euler characteristic two. These conditions make each link
a closed connected triangulated surface; the classification of
closed surfaces implies that it is a 2-sphere. Consequently the
original complex is a closed combinatorial 3-manifold. Connectedness,
closed triangle incidences and tetrahedral orientation constraints
are checked separately. The Euler characteristic must be zero.
The verifier does not infer a sphere from rational homology alone.

A fundamental-group presentation collapses a spanning tree of
the 1-skeleton. Every remaining oriented edge is a generator,
and every oriented triangle supplies a relation. A Tietze
elimination solves a relation containing exactly one occurrence
of a generator or its inverse, substitutes that word into the
other relations and removes the generator and its defining
relation. Free cancellation and substitutions are checked in
the original generator universe, with exact step indices.
If no generators remain the group is trivial. The greedy search
can stall even for a trivial group; unresolved is not nontrivial.
A separate checker accepts a nonzero homomorphism to a finite
cyclic group, which proves nontriviality of the supplied presentation.

The status sphere_via_known_poincare means the finite evidence
establishes the hypotheses of the known topological Poincaré
theorem (closed, connected, simply connected 3-manifold), so the
realization is homeomorphic to S³ under that theorem. The theorem,
surface classification, edge-path presentation and Tietze
equivalence are mathematical dependencies, not newly formalized
in this implementation. It does not automatically recognize all
triangulations of S³.

## Bistellar transformations

```python
from mathos.research.poincare_engine import transform, verify_transform
moves = [
    {"kind":"1-4","simplex":[0,1,2,3],"opposite":[5]},
    {"kind":"2-3","simplex":[0,1,2],"opposite":[4,5]},
]
c = transform(f,moves)
assert verify_transform(f,c["end"],c)
```

The four three-dimensional moves 1-4, 4-1, 2-3 and 3-2
replace A * boundary(B) by boundary(A) * B. The full star
of A must be exactly the specified join with boundary(B);
B must be absent from the complex. The vertex sets of A and
B are disjoint, of the appropriate sizes. Every output is
revalidated as a closed connected combinatorial 3-manifold.
Replay binds the original and final tetrahedron sets, including
the intermediate face counts. By the standard bistellar move
theorem these steps preserve PL homeomorphism type.
A failed proposed move proves nothing about whether another
transformation chain exists. No complete Pachner search is
implemented.

The rational cohomology API from #375 can independently check
the Betti numbers for these examples. It does not replace the
fundamental-group proof or detect all integral torsion.

## Formal contracts and verification

formal/TopologyValidation.lean supplies pinned Lean/Mathlib
group algebra for positive and negative generator elimination,
a nontrivial group-image witness and alternating boundary
cancellation. These are local mathematical contracts. They
are not an end-to-end formalization of simplicial manifolds,
Tietze transformations, bistellar invariance or Poincaré.

```sh
python -m unittest discover -s tests -p 'test_poincare_engine.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/TopologyValidation.lean
```

Tests include the boundary of a 4-simplex with Betti numbers
(1,0,0,1), disconnected and singular links, invalid group
witnesses, all four bistellar moves and a chain of 40 subdivisions
ending in 125 tetrahedra. CI must confirm execution.

There is no fixed application-level tetrahedron, generator or
move-count ceiling. Repeated incidence construction and group
word substitution can be expensive, and full replay stores
intermediate evidence. The current verifier shares local
implementation with the producer. Metric geometry, curvature,
Ricci flow, surgery and the historical analytic proof are not
implemented. No original theorem or Millennium Prize solution
is claimed. The six unsolved problems still require substantially
more mathematics and independent validation.
