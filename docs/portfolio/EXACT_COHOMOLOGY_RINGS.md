# Exact finite cohomology rings over F2

For a finite ordered simplicial complex, transpose the mod-two boundary
matrices. Replay column reduction of each coboundary map and extend an
image basis to a cocycle basis. Quotient representatives form a
cohomology basis, independently dimension-checked against homology.

For cochains a in degree p and b in degree q the Alexander-Whitney rule is
(a cup b)(v0,...,v[p+q]) = a(v0,...,vp) b(vp,...,v[p+q]).
For every pair of cocycle basis representatives the packet records
the product's quotient coordinates and an explicit coboundary witness.
The verifier checks these equalities, the cochain Leibniz identity on
basis pairs, and associativity, graded commutativity (signs trivial over
F2), and unit on the quotient basis. Bilinearity extends these finite
checks to all classes. Zero-dimensional empty complex uses the zero ring.

Order-preserving simplicial maps induce pullbacks by transposing their
chain maps, with degenerate simplices mapped to zero. Replay verifies
quotient witnesses and preservation of products and unit. Filtration
inclusions provide reverse-direction cohomology ring maps; their
degree-wise ranks are compared with independently replayed persistent
homology ranks. This is not a full classification of persistent rings.
The queue persists submitted finite complexes and replays content-bound
packets after restart; it does not autonomously enumerate all complexes.

Benchmark: RP2 and the wedge of a circle with a sphere both have F2
Betti numbers (1,1,1), but their degree-one squares are respectively
nonzero and zero. Thus the ring detects information beyond these numbers.

This implementation is exact finite Python replay, not a Lean proof of
the algorithm. Restricted to F2, ordered maps, finite complexes; no
integral cohomology, Steenrod operations, general homotopy
classification or new mathematical theorem claimed. Work grows with
complex size; no fixed application-level dimension cutoff.

Run: python -m unittest discover -s tests -p 'test_exact_cohomology_rings.py' -v
