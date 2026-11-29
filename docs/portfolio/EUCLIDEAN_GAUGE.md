# Euclidean quantum field, gauge measure and continuum reconstruction models

## Targeted audit

This milestone builds on PR #418 and its prerequisites #415 and #413.
The updated pinned workflows 46205987034, 46205991982 and 46206204479
were queued at audit time. No completed result was available to
justify further prerequisite repairs. The audit inspected the finite
positive transfer and reflection Gram implementation, classical SU(n)
lattice gauge configurations, interval exponential arithmetic, and the
seven-track gap overlay. A classical gauge configuration alone is not
a quantum probability measure, and a positive finite transfer matrix
alone is not a continuum quantum field construction.

## 1. Gaussian Schwinger moments and reflection

For 0<r<1 the stationary scalar Gaussian chain has variance one and
covariance C(i,j)=r^|i-j|. Construct it from independent standard
Gaussian innovations as X_(j+1)=r X_j+sqrt(1-r^2) Z_(j+1), with
stationary initial distribution. Equivalently, the two-sided stationary
chain is the convergent Gaussian series in past innovations.
Its covariance matrices are positive semidefinite; repeated times
may make them singular. The checker constructs and verifies exact
rational LDL^T factors.

Wick's formula gives all finite moments: odd moments vanish, and
even moments are the sum over pair partitions of products of
covariances. The memoized recursion pairs the first insertion with
each other insertion, keeping multiplicities even when times repeat.
Input moments have at most twenty insertions.

For real monomials M_i supported at nonnegative integer times,
reflection sends time t to -t. The matrix

    K_ij = E[(theta M_i) M_j]

is computed by Wick's formula and checked by exact LDL^T. The
stationary reversible Gaussian Markov property makes past and future
conditionally independent given X_0; hence for every real polynomial
F of the future, E[(theta F) F]=E[(E[F|X_0])^2]>=0. This proves the
reflection condition for the model, including arbitrary linear
combinations of the supported monomials. The finite nullspace and
rank are computed independently by rational row reduction. Each
monomial in the Gram input has degree at most ten.

Exact decimation by integer stride b maps r to r^b, since the
restricted covariance is (r^b)^|i-j| and Gaussian distributions
are determined by covariance. All represented moments are replayed.
These are scalar Euclidean time models, not relativistic fields in
four dimensions.

## 2. Open planar Z2 gauge probability

On the open rectangular w by h plaquette lattice, each undirected
edge has sign U_e in {-1,+1}, and P_p is the product of signs around
plaquette p. With uniform product Haar measure on edges define density

    density(U) = prod_p (1+r P_p), 0<=r<1.

This is a normalized non-Gaussian link probability measure. Horizontal
edges together with vertical edges along x=0 form a spanning tree.
Fix its signs to +1 by a vertex gauge transformation. In each row,
the remaining vertical signs are recursively obtained by multiplying
the supplied plaquette signs. The map between nontree edge signs and
plaquette signs is bijective. Uniform edge Haar measure therefore
pushes forward to independent uniform plaquette signs. The density
factorizes, so the normalized partition function is one and the
plaquette probabilities become (1+r)/2 and (1-r)/2. This normalization
uses normalized Haar measure, not unnormalized summation over links.
The construction relies on open boundaries; periodic topology
would impose a global plaquette relation and is not included.

Vertex signs act by U_xy -> g_x U_xy g_y. Every plaquette sign and
closed Wilson cycle is invariant, since each vertex factor cancels.
The code reconstructs all links in tree gauge, transforms them and
checks every plaquette. It computes the density and exact probability
of the resulting single configuration.

For a set S of plaquettes, its mod-two boundary cancels shared edges.
The associated Wilson product is prod_(p in S) P_p, so

    E[W(boundary S)] = r^|S|.

Multiple surfaces multiply by symmetric difference. This yields exact
area-law expectations and correlations even for disconnected surfaces.
For independent disjoint b by b blocks, the coarse plaquette product
has mean r^(b^2), with independence preserved. This is an exact block
map on plaquette marginals, not a general nonabelian renormalization
group flow. The test suite independently enumerates the full 128-link-
configuration probability space of two adjacent plaquettes.

## 3. Quantitative free continuum Euclidean time limit

Fix mass m>0 and time spacing h>0 with mh<1, using rational lattice
rate r_h=1-mh. For integer n>=0, the elementary inequality

    0 <= exp(-x)-(1-x) <= x^2/2, 0<=x<=1

follows by integrating the bounds 0<=1-exp(-x)<=x. A telescoping
power difference between bases in [0,1] gives

    0 <= exp(-mnh)-r_h^n <= n(mh)^2/2.

At fixed physical rational times on the grid, covariance errors
are at most D*m^2*h/2 where D is their time diameter. Each even
moment of order 2k is a sum of (2k-1)!! products of k covariances,
all in [0,1]. Therefore its absolute error is at most
k*(2k-1)!!*D*m^2*h/2. Odd moments are exactly zero. The code encloses
continuum moments with this bound, and encloses the exponential
covariance separately using the existing outward-rounded Grid.
The bounds give convergence along time grids containing the fixed
times; general times follow by continuity of the covariance.

The continuum covariance exp(-m|t-s|) is that of a stationary
Ornstein-Uhlenbeck process (a free Euclidean time field).
The Gaussian covariance is consistent under restriction and yields
a Gaussian process by the classical extension theorem. The stationary
Gaussian Markov semigroup on L2 of standard Gaussian measure has
Hermite polynomials as a complete orthogonal eigenbasis. This follows
from the conditional Gaussian generating function and classical
Hermite completeness. For the discrete chain, degree n has eigenvalue
r_h^n. The positive continuous Hamiltonian has eigenvalues mn,
including one constant vacuum and first excited energy m. Its
discrete logarithmic gap obeys

    m <= -log(1-mh)/h <= m/(1-mh).

The logarithmic inequalities follow by integrating 1/(1-x) over
[0,mh]. The gap converges to m, and the lower bound is uniform in
h. The engine records finitely many Hermite energies and exact
omitted transfer norm r_h^(N+1), with the infinite spectral tail
specified symbolically. This is a genuine explicit free 0+1-
dimensional continuum gap model under stated classical mathematical
dependencies, not a 3+1-dimensional field or interacting gauge gap.

## 4. Planar area scaling

Let cell area a>0 and tension sigma>0 satisfy sigma*a<1. Set
r=1-sigma*a and N=A/a an integer. The lattice Wilson expectation
is exactly r^N. At fixed physical area A the same power inequality
yields

    0 <= exp(-sigma*A) - (1-sigma*a)^N
       <= N*(sigma*a)^2/2 = A*sigma^2*a/2.

An outward-rounded exponential interval provides a separate
enclosure of the limit. Thus planar Wilson expectations converge
with an explicit error modulus, while block maps preserve exact
products on the discrete lattice. This is not a proof that an area
law implies a mass gap; no continuum gauge field reconstruction is
asserted from these single-loop bounds.

## 5. Assurance and research boundaries

Three engines, eleven regression methods and seven scoped Lean
contracts are wired into the pinned workflow. Tests check repeated
Gaussian times, odd and fourth moments, rank-deficient reflected
Gram matrices, exact decimation, independent gauge enumeration,
shared-edge cancellation, gauge transformations, block maps,
scaling errors, Hermite energies and forged records. The formal
contracts address sign normalization, powers, bounded product
perturbation, logarithmic gap, positivity of weighted squares and
gauge cancellation. Lean 4.14.0 and Mathlib revision
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 remain pinned with strict
warnings and sorryAx rejection. The analytic Gaussian and continuum
arguments are mathematical dependencies, not end-to-end formal
refinement of Python code.

All seven TGA tracks receive scoped support and source fingerprints.
Yang-Mills gains explicit Euclidean probability and reconstruction
benchmarks; the other six tracks receive indirect or optional
support only. No canonical claim is promoted. The nonabelian
interacting four-dimensional gauge measure, uniform physical mass
gap for that theory, full Osterwalder-Schrader reconstruction,
renormalization and complete Lean refinement remain open. No
Millennium Prize solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_euclidean_gauge.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/EuclideanGauge.lean
```
