# Split finite chain certificates

Given adjacent binary differentials D:F2^p -> F2^n and A:F2^n ->
F2^m with AD=0, use independently verified split rank factors for
both maps. Extend the incoming image basis to a cycle basis using
the kernel projection I+RC of the outgoing rank factor. Complete
it with the outgoing right-inverse columns. The packet includes
a full basis P and inverse Q. Replay checks both inverses, the
boundary and complement bindings, and that the proposed cycle
basis is killed by A. This establishes rank-nullity and quotient
dimension n-rank(A)-rank(D) computationally.

The three coordinate projections E,F,G onto boundaries, homology
representatives and the complement respectively satisfy E+F+G=I,
mutual orthogonality and idempotence. The verifier checks E=DU,
G=SA, ED=D, FD=0, AE=AF=0 using independent multiplication.
Every cycle x then has x=D(Ux)+Fx and coordinates given by its
homology block in Qx. Coordinates are invariant under boundary
addition. A whole finite chain uses one packet per degree and
checks Euler characteristic independently.

Lean implements an executable checker of the core split equations
and general matrix identities for cycle decomposition and boundary
invariance. Data-only numerical instances are generated from validated
Python certificates and checked in pinned Lean. The Lean checker
does not check the entire P/Q basis packet or formally prove the
rank-nullity dimension theorem; it proves the stated decomposition
and boundary invariance implications. Python verifies the extra
projection and rank properties. No proof of the Python translator
or full simplicial/Smith algorithm is claimed.

The generic boundary-list interface avoids importing the still-unverified
topology branches. Stacked on #505, whose fresh CI is pending. No merge,
mathematical novelty or independent acceptance is claimed.

Run: python -m unittest discover -s tests -p 'test_split_chain_certificates.py' -v
