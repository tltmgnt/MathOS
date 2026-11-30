# Exact cohomology operations over F2

On finite ordered simplicial complexes, use the parity-split face
formula for cup-i. For a simplex of dimension n and i >= 0, sum over
ordered subsets U of size n-i of vertex indices. Split U into even and
odd subsets by the parity of u_j+j (j starts at one), delete those
indices from the two factors, and evaluate the cochains. Terms with
incorrect factor dimensions vanish. The i=0 formula agrees with the
Alexander-Whitney product.

For a degree-d cocycle a, Sq^k(a) is a cup_(d-k) a for 0 <= k <= d,
and zero for k>d. The independent mod-two Bockstein is the signed
integer differential of a binary lift divided by two, reduced modulo
two. This is the connecting homomorphism for the Z/4 coefficient
extension. The square and Bockstein packets carry explicit
coboundary witnesses for coordinates in the existing quotient basis.

Replay checks that the squares kill coboundaries and that cross terms
between cocycle generators are coboundaries. Bilinearity then gives
descent and additivity on the finite complex. It checks Sq0, the top
square, Sq1 squared, the Cartan and degree-compatible Adem relations
on basis classes, and independently checks Bockstein equals Sq1.
Naturality is checked on target basis classes of supplied ordered
simplicial maps, with compatible replayed ring packets. This is a
finite computational check, not a general proof of the Steenrod axioms.

Regression fixtures: RP2 has a nonzero first square and Bockstein,
while a circle wedged with a sphere has zero first square. A full
3-simplex exercises cup0 and higher differential identities on
cochain basis pairs. Other tests cover empty complexes, degeneracies,
naturality and packet tampering.

No fixed dimension or operation-count cap beyond the finite input
complex. Complexity increases rapidly. No integral Bockstein,
odd-prime reduced powers, general homotopy equivalence, persistent
operation queue, spectral sequence, or Lean certification is claimed.
No new mathematical-literature result is claimed.

Run: python -m unittest discover -s tests -p 'test_exact_cohomology_operations.py' -v
