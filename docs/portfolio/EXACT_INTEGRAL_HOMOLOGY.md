# Exact integral homology and torsion discovery

The integral laboratory extends the finite simplicial topology engine to
bounded chain complexes of finite free abelian groups. Input dimensions
and signed integer differential matrices must have compatible shapes and
compose consecutively to zero. Empty degrees and rectangular matrices
are explicitly supported.

## Smith certificate and integral kernel lattice

A Smith certificate is a list of elementary row and column swaps,
negations and additions of integer multiples of distinct rows/columns.
Every step is unimodular. The checker replays all operations on the
original matrix, requires all off-diagonal entries to vanish, and checks
the nonnegative divisibility-ordered diagonal. It accepts no claimed
rank or diagonal without replay.

For a differential A : C_d -> C_(d-1), write U A V = D. While
replaying column operations, the checker carries their inverse action
on the incoming matrix B : C_(d+1) -> C_d, yielding V^(-1) B.
The first rank(A) rows must vanish. The remaining rows express the
incoming image in an integral basis of ker(A), not merely a rational
nullspace basis. A second Smith certificate for this remaining matrix
gives the quotient by boundaries. Nonunit positive diagonal entries
are the torsion invariant factors; unused kernel coordinates give the
free rank.

For example, with outgoing differential [2,4] and incoming column
[-6,3], a primitive kernel vector is (-2,1), and the incoming image
is three times that vector. The middle homology is Z/3, while degree
zero is Z/2. Treating a rational nullspace as an integral lattice
would not justify these torsion factors.

## Independent arithmetic cross-checks

Fraction-based Gaussian elimination independently checks differential
ranks. The free ranks agree with rational Betti numbers and their
alternating sum with the chain Euler characteristic.

For any supplied prime p, direct elimination over F_p is compared
with the universal-coefficient prediction: the free rank in degree d
plus the number of p-divisible invariant factors in degrees d and d-1.
This is a check of that relationship on a finite input, not a formal
proof of the universal coefficient theorem. For simplicial inputs the
mod-two result is additionally compared with the existing binary
simplicial engine.

## Durable exploration

```python
from mathos.memory.exact_integral_homology import IntegralLab

lab = IntegralLab("integral.sqlite")
try:
    rid = lab.expand()
    lab.step()
    assert lab.result(rid)["groups"][1]["torsion"] == [2]
finally:
    lab.close()
```

The cursor generates two-term complexes with differential multiplication
by successive integers m >= 2, exhibiting cyclic torsion in degree one.
Explicit finite free complexes and simplicial facets can also be submitted.
Candidate IDs bind canonical chain data; retrieval replays certificates.
The queue is single-coordinator and uses finite computational resources.

## Verification and limitations

Seven regression methods cover exhaustive 2-by-2 Smith determinant
comparisons, rectangular kernel transport, mixed free and torsion groups,
prime-field checks, standard simplicial spaces, tamper controls and
durable restart. In particular, the real projective plane regression
expects H_1 = Z/2, unlike its rational homology. Dedicated CI independently
runs these exact Python tests.

The implementation does not certify Smith soundness in Lean, construct
homology group operations or induced homology maps, compute cup products,
or implement general derived functors or spectral sequences. The generated
torsion family is a standard reviewed chain template, not novel
mathematical-literature discoveries. No open-problem solution is claimed.
