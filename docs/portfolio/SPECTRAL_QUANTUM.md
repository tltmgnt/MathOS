# Spectral theory, operator algebras and quantum mathematical reconstruction

## Audit and dependencies

The targeted audit inspected infinite_hilbert.py (bounded diagonal
operators with geometric tails), hilbert_operators.py (finite norm
and contraction certificates), finite_spectral_gap.py (finite
orthogonal-complement gap bounds), yang_mills_engine.py (classical
finite-lattice configurations and covariant Laplacians),
riemann_engine.py (certified point enclosures for zeta), and
formal/FunctionalAnalysis.lean. None constructs the four-dimensional
interacting quantum field or a Hilbert-Polya operator.

PR #411's repaired pinned workflow passed. PR #413's Python tests
passed; the modal derivative repair resolved the proof goal but
strict lint rejected unnecessary sequence-focus operators in workflow
46205388932. Replaced them with sequential tactics in PR #413
commit 7913261dc00fb4f84dabaa2ce23f4a3365bd30db and incorporated the
repair into #415 and this branch. Reverification is required.
The #415 pinned workflow was queued at audit time.

## 1. Explicit unbounded self-adjoint operator

The Hilbert space is R^n direct sum l2(N), or its complexification.
Supply a symmetric rational n by n block B, nonnegative rational
eigenvalues and a complete orthogonal rational eigenbasis (not
necessarily normalized). The checker verifies the eigen-equations,
orthogonality and nonzero basis norms. Not every symmetric rational
matrix has such a rational eigenbasis; the input restriction matters.
The diagonal tail has eigenvalues d_j=a+b*j^p, j>=0, with positive
rational a,b and positive integer p.

The maximal operator domain consists of finite block vectors and
tail vectors satisfying sum d_j^2 |x_j|^2 < infinity. Finite-support
vectors form a dense subspace. Testing the adjoint against each
coordinate basis vector shows that its domain is precisely the
same weighted-l2 space and its action agrees coordinatewise.
This gives a positive self-adjoint unbounded operator on its
maximal domain. The spectral resolution follows from the explicit
orthogonal basis. The Python code verifies the finite block and
tail parameters, not the full Hilbert-space theorem in Lean.

For a real threshold t, the projection onto eigenvalues <=t
is a sum of finite-block rank-one orthogonal projections together
with a finite initial segment of the tail. Binary search computes
the number of tail indices without enumerating them, including
eigenvalue multiplicity and equality at the endpoint. The kernel
dimension counts zero block eigenvalues; the positive gap is
the minimum of a and the positive block eigenvalues.

For shift s>0, the resolvent (H+sI)^-1 has the exact finite-block
inverse obtained from the eigenbasis. The code checks both inverse
identities. Retaining N tail coordinates gives an exact omitted
operator norm

    1/(s+a+b*N^p).

The inverse maps the whole Hilbert space to the maximal domain,
since d_j/(s+d_j)<=1. The omitted norm tends to zero, proving
compactness of this resolvent as a norm limit of finite-rank
operators. The modulus uses exact binary search to obtain strict
error below a supplied positive rational tolerance. The
construction is for the specified direct-sum model, not general
unbounded operator perturbation theory.

For t>0, the heat semigroup is diagonal in the same basis.
The trace is the sum of exp(-t eigenvalue) including multiplicities.
For j>=N, j^p>=N^p+j-N, so the omitted trace is bounded by

    exp(-t(a+b*N^p))/(1-exp(-tb))
      <= exp(-t(a+b*N^p))*(1+tb)/(tb).

The second inequality uses exp(x)>=1+x. Existing outward-rounded
dyadic exponential intervals enclose the finite sum and tail
leading factor; a rational bound avoids a rounded zero denominator.
The result is a trace enclosure, not a heat-kernel reconstruction
on arbitrary manifolds. Finite trace for positive time is established
in this explicit model. The retained heat-trace count is capped at
100000 and precision at 256 bits; other integer searches are symbolic
but remain limited by computational resources.

## 2. Finite matrix states and GNS quotient

For a real symmetric positive semidefinite rational density D
of trace one, define the state phi(A)=Tr(D A) on the finite real
matrix algebra with transpose involution. Its complexification
gives the familiar complex matrix state with adjoint. Positivity
follows from phi(A* A)>=0. The checker replays an exact LDL^T
factorization for the density and the Gram matrix

    G_ij=Tr(D A_i^T A_j).

This verifies positivity on every linear combination of the
supplied observables, not just selected test vectors. Null
combinations are the kernel of G; exact rank and nullspace
calculations determine the represented quotient dimension.
The whole GNS space has dimension n rank(D): the map
A -> A D^(1/2) identifies the quotient with its image, using
the usual finite-dimensional positive square root theorem.
No rational square root of D is required by the code.

For a left-action matrix L, check q^2 I-L^T L>=0 and the
corresponding Gram inequality G_image<=q^2 G. Hence the
zero-norm subspace is preserved and left multiplication
descends to a bounded action on the quotient. This is an exact
finite model of a GNS representation; general C-star algebras,
infinite von Neumann algebras and QFT representations are
not constructed here.

## 3. Positive transfer and reflection certificates

A real symmetric rational transfer operator T acts on a finite
Hilbert space of dimension at least two. The supplied nonzero
vacuum v satisfies Tv=v. Let P=vv^T/<v,v> and Q=I-P.
For rational 0<alpha<=rho<1, check

    T-alpha I >=0,
    rho Q-(T-P) >=0.

These are exact PSD factorization checks. Symmetry makes the
vacuum complement invariant. On that complement the eigenvalues
lie in [alpha,rho], so the vacuum eigenspace is exactly one
dimensional. For time step h>0 the finite spectral calculus
defines H=-log(T)/h, a self-adjoint nonnegative Hamiltonian.
The excited eigenvalues are at least -log(rho)/h >= (1-rho)/h.
The latter bound is rational, strict positive, and uses
log(rho)<=rho-1. No diagonalization or numerical logarithm is
required for this lower bound.

Given insertions (t_i,f_i) with nonnegative integer times,
the reflected Gram matrix is

    K_ij=<f_i,T^(t_i+t_j) f_j>
        =<T^t_i f_i,T^t_j f_j>.

Both sides are computed independently with exact matrix powers
and checked equal. LDL^T establishes positivity on the finite
span of all specified insertions, and rank/nullspace give its
quotient dimension. This is a discrete-time reflection Gram
benchmark, not the full Osterwalder-Schrader axioms on
Schwinger distributions or a quantum gauge-field construction.
The ordinary Gram factorization alone does not establish
reflection positivity of an interacting field measure.

The connected correlation at integer time n is
<Qf,T^n Qg>. Its squared modulus is bounded by
rho^(2n) ||Qf||^2 ||Qg||^2. The code checks the actual
correlation and bound. An explicit all-dimension family
T=P+rho Q with P projecting onto the first coordinate has
uniform lower gap (1-rho)/h when the parameters are fixed,
without constructing matrices of arbitrary size. This does
not certify a continuum limit or identify increasing carriers.
In particular a sequence with rho tending to 1 and fixed h
need not retain a positive gap lower bound.

## 4. Verification and TGA

Three new engines, ten adversarial regression methods, and eight
separate Lean theorem contracts are integrated into the pinned
Mathlib workflow. Lean 4.14.0 and Mathlib revision
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 are retained; strict
warnings and axiom reporting reject sorryAx. The Lean statements
verify supporting inequalities, including the logarithmic gap
inequality via Mathlib, positive Gram sums, null-space preservation
and an actual bounded linear map norm bound. They do not
kernel-check the unbounded self-adjoint operator construction,
spectral theorem or transfer reconstruction.

Tests cover incorrect eigenvalues, singular basis, non-growing
tail, exact threshold counts, large symbolic compactness cutoffs,
heat trace enclosures, singular density and null directions,
indefinite density, invalid transfer, extra vacua, correlations,
and reflection Gram tampering.

The seven-track gap overlay and fingerprints retain all canonical
proof states. Yang-Mills gains finite transfer and state
benchmarks, Riemann gains an explicit spectral model and counting
certificates, and the other tracks gain indirect spectral or
inequality infrastructure. No operator here has been related to
the zeta zeros. No continuum Yang-Mills probability measure,
full OS reconstruction, interacting mass gap or new Millennium
Prize solution is claimed. All general integration nodes remain open.

Run:

```sh
python -m unittest discover -s tests -p 'test_spectral_quantum.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/SpectralQuantum.lean
```
