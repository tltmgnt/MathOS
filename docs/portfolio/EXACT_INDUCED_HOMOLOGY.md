# Exact induced simplicial homology over F2

This layer extends exact simplicial homology with finite map discovery. For
a simplicial vertex map f, degenerate simplices map to zero. The predecessor
checks the chain-map equations. In degree d, use its verified cycle
representatives for bases of source and target homology. For every source
representative z, solve f(z) = sum_j a_j w_j + boundary(b) over F2. The
packet records the coordinate column a and the original incoming-boundary
coefficient mask b. Independent replay checks each equality and rank
transcript. The verified quotient bases guarantee unique coordinates.

Rank, kernel dimension and cokernel dimension follow by rank-nullity.
Composition is checked by multiplying the bit-mask matrices in compatible
bases. A filtration inclusion gives the rank invariant, independently
compared to the number of barcode intervals alive at both endpoints.
Intervals are half-open; zero-length bars do not contribute.

All vertex assignments between supplied finite complexes are enumerated
without a fixed application-level map count limit. A candidate is called
a homology isomorphism only if all degree kernels and cokernels vanish.
This is not a test of homotopy equivalence. Enumeration is streaming but
not durable across restart; the predecessor has a durable complex queue.
No integral homology, cup products, arbitrary infinite spaces, or Lean
certification is claimed. These are exact finite computational packets.

Run: python -m unittest discover -s tests -p 'test_exact_induced_homology.py' -v
