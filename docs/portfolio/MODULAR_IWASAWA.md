# Local Galois representations, modular forms and p-adic Iwasawa benchmarks

## Audit and scope

PR #436 and PR #438 passed all eleven workflows, including
pinned Mathlib runs 46211874776 and 46212384711. The latter
includes the canonical-height, rank-one saturation, local
invariant and conditional refined BSD regression suite.
This branch is stacked on #438 without merging it. The
audit reused the existing elliptic point-count engine,
congruent curve L-coefficients, and finite-field Galois
cohomology engine. No new completed prerequisite failure
was found. Verification of the new implementation is separate.

## 1. Actual local Frobenius data

For an integral short Weierstrass model with good reduction
at p>=5, count points over F_p using the existing engine.
For a coefficient prime ell distinct from p, the classical
ell-torsion/Frobenius theorem gives characteristic polynomial

    X^2 - a_p X + p, a_p = p+1-#E(F_p).

The finite module is E[ell](overline F_p), with arithmetic
Frobenius acting on points. Its determinant is p modulo ell
by the Weil pairing. A companion representative is

    [[0,-p],[1,a_p]] mod ell.

If the characteristic polynomial is separable modulo ell,
this determines the actual conjugacy class over F_ell.
If it has a repeated root, characteristic polynomial data
alone generally do not distinguish a scalar action from a
nontrivial Jordan block. Both possible classes are retained
unless an independent restriction resolves the ambiguity.
In particular when the repeated root is 1, a scalar action
would make all ell^2 torsion points rational over F_p;
divisibility of the actual point count by ell^2 is necessary.
Failure of that divisibility excludes the scalar action.
Passing it is not a scalar certificate.

At ell=2, the three nonidentity geometric 2-torsion points
are in bijection with the three roots of the separable cubic.
Frobenius acts by their permutation, and GL_2(F_2) is the
permutation group on these points. Three F_p roots give
identity, one root gives a transposition, and no root gives
a three-cycle. This resolves the conjugacy class even in
characteristic-polynomial repeated-root cases. The code
counts the roots independently.

For each retained representative, powering by extension
degree k computes the F_(p^k) Frobenius action. The existing
procyclic Galois engine computes H^0=ker(T-I) and
H^1=coker(T-I) on that finite discrete module. When several
classes remain, cohomology is reported separately for every
candidate, not asserted to be a unique geometric invariant.

This uses the classical good-reduction Frobenius polynomial,
torsion and cohomology facts; it is not a global G_Q
representation, a construction of the full Tate module,
a proof of irreducibility, or a global Selmer computation.
Coefficient primes are capped at 257 and extension degrees
at 256, in addition to existing good-prime limits.

## 2. Independent modular q-expansion and Hecke arithmetic

The classical normalized weight-two level-32 newform for
E_1: y^2=x^3-x has eta product

    f(z)=eta(4z)^2 eta(8z)^2
        =q prod_{n>=1}(1-q^(4n))^2(1-q^(8n))^2.

Rather than derive this expansion by the elliptic Euler
recurrence, compute the finite prefix directly by multiplying
the integer polynomial factors. Since the omitted factors
start above the requested degree they cannot change the
retained coefficients. For the quadratic twist E_d with
odd positive squarefree d<=99, multiply each odd coefficient
at index n by the Jacobi symbol (d/n), and set even
coefficients to zero. This agrees with the twist character
at odd indices; the even coefficients of this newform vanish.
The classical level and twisting correspondence are stated
dependencies. For primes dividing d the symbol is zero, in
agreement with the additive local Euler factor.

Compare the resulting independent modular prefix against
the actual good-prime point counts and the bad-prime and
multiplicativity arithmetic in congruent_lfunction.py.
For p not dividing the level N, the weight-two Hecke
operator on q-expansions has coefficients

    (T_p f)_n = a_(pn)+p a_(n/p),

where the second term vanishes unless p divides n. At bad
primes use (U_p f)_n=a_(pn). Check the equality to a_p a_n
over every output index, using a prefix long enough to
include every requested coefficient. The input cap is 512.
The normalized eta product, its newform identity and twist
correspondence are known modular-form theorems, not results
deduced from finite coefficient agreement. No full
Eichler-Shimura or global modularity proof is claimed.

## 3. A bounded p-adic measure with exact refinement

Let p be prime and c>1 an integer prime to p. Put m=p^n.
For 0<=a<m choose b in [0,m) with c*b congruent to a mod m.
Use the first Bernoulli polynomial B1(x)=x-1/2 and define

    mu_c(a+m Z_p) = B1(a/m)-c B1(b/m)
                 = (a-c*b)/m + (c-1)/2.

The first term is an integer. The second is p-integral for
odd p, and for p=2 it is an integer because c is odd.
Thus every cylinder value belongs to Z_p, uniformly in
the level. The code stores twice the mass as an exact
integer, including for p=2. These are signed p-adic
measure values, not nonnegative real probabilities.

The identity

    sum_{j=0}^{p-1} B1((a+j*m)/(p*m)) = B1(a/m)

follows by summing j. The inverse-c map is a bijection of
the children over a onto the children over b. Consequently
the regularized distribution also satisfies the parent
equals sum of children identity at every level. This
provides a bounded Z_p-valued measure on clopen cylinders,
extending to integration of continuous Z_p-valued functions
by uniform approximation with locally constant functions.
The implementation independently sums the children for
the requested levels and checks exact equality. Total mass
is (c-1)/2. The general construction follows from the
formula and uniform p-adic integrality, not merely from
observed finite-level consistency.

## 4. Certified Amice moments and Iwasawa invariants

For the explicit measure above, on Z_p or its clopen unit
subset, the Amice coefficients are

    A_j = integral binom(x,j) dmu_c(x).

For x congruent to y modulo p^n, the integer polynomial
x(x-1)...(x-j+1) has difference divisible by p^n.
Dividing by j! loses at most v_p(j!) digits. Hence
binom(x,j)-binom(y,j) lies in p^(n-v_p(j!)) Z_p.
Uniform p-integrality of the cylinder masses and the
nonarchimedean triangle inequality give the same error
bound for any refining Riemann sum of the moment. This
proves a modulus for the limit: a sum over residues
modulo p^n determines A_j modulo p^k whenever
n>=k+v_p(j!). The restriction to units requires n>=1.
Legendre's formula computes v_p(j!) exactly.

The code checks the level inequality and computes all
moments through the requested degree modulo p^k,
handling division by two separately at p=2. It rejects
insufficient precision rather than return an uncertified
moment. It supports degree at most 32 and at most 100000
residues per level, so small-prime low-precision
examples are the intended benchmarks.

This constructs a bounded regularized Bernoulli measure
and its additive Amice transform, not the modular-symbol
measure of an elliptic curve. The cyclotomic character,
Teichmuller decomposition and an elliptic p-adic L-function
interpolation theorem are not implemented.

For a nonzero polynomial F(T) in Z_p[T], viewed in Z_p[[T]],
the classical Weierstrass invariants are mu=min_j v_p(a_j)
and lambda=the first j attaining that minimum. If all
coefficients are known modulo p^k and one is nonzero
modulo p^k, the checker determines these invariants for
every polynomial lift of the represented degree bound.
If every residue is zero, it reports only mu>=k,
with both exact invariants unresolved (the zero lift
has no finite Weierstrass invariants). This inference
does not apply to an arbitrary infinite series prefix,
whose unknown tail might change mu or lambda.
No Selmer module is identified with the polynomial.

## 5. Assurance and remaining obligations

Three engines, ten regression methods and six scoped
Lean contracts are integrated in the pinned Lean 4.14.0 /
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 workflow,
with warning-as-error and sorryAx rejection. The tests
target actual 2-torsion action, ambiguity retention,
Frobenius extension powers, independent eta twists,
good/bad Hecke identities, measure refinement including
p=2, certified moment stabilization and unresolved
polynomial invariants. Formal contracts check supporting
companion, recurrence, Bernoulli and divisibility
identities, not end-to-end formalization of the engines.

The seven-track TGA overlay and source fingerprints are
updated; canonical proof obligations remain unchanged.
Global Galois representations, modular symbols, elliptic
p-adic L-functions and interpolation, Selmer module
structure, Euler systems/Kolyvagin classes and Iwasawa
main-conjecture comparisons remain outstanding. No BSD
or other Millennium Prize proof is claimed.

Run:

    python -m unittest discover -s tests -p 'test_modular_iwasawa.py' -v

In the pinned Mathlib checkout:

    lake env lean -DwarningAsError=true /path/to/MathOS/formal/ModularIwasawa.lean
