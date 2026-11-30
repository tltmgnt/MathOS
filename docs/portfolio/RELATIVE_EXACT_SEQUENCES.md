# Relative homology and exact sequence certificates

A finite binary chain complex X and an ordered coordinate subset in each
degree specify A. Reject subsets not closed under the boundary. The
complement coordinates give the quotient complex X/A. Independently
verify all three chain packets using split certificates.

The inclusion and quotient maps are computed on homology representatives.
The connecting map takes a quotient cycle, lifts it using its complement
coordinates, applies the ambient differential and restricts to A. Every
map column has a quotient-coordinate and boundary-lift witness. The
off-diagonal chain-square equation verifies descent of the connecting map.
The induced sequence is ordered from top degree down, starting and ending
with zero maps. Every consecutive pair has a split local certificate with
zero homology, so exactness follows by independently checking both the
zero composite and the rank/basis/projection identities.

The Lean checker verifies AD=0 and DU+SA=I for a local pair of maps,
and proves Ax=0 iff x=Dz for some z. Numeric witnesses from every term
of a small relative sequence are rendered and checked in pinned Lean.
This is not a formal proof of the general long exact sequence theorem
or the Python translation; the formal statement is local matrix exactness.

Tests cover interval endpoints, disk and its boundary, all coordinate
subsets of a small complex, empty/full subcomplexes, and tampering.
Stacked on #507 without importing the unfinished simplicial stack.
Finite F2 only; integral long exact sequences, general noncoordinate
embeddings, mapping cones and spectral sequences remain outstanding.
No new theorem or main merge claimed.

Run: python -m unittest discover -s tests -p 'test_relative_exact_sequences.py' -v
