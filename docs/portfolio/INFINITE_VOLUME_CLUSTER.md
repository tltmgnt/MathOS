# Infinite-volume lattice fields, polymer expansions and constructive lattice gaps

## Scope and audit

This milestone extends PR #475 at 30ed8b174c5e070260619e5d6e3ca433541194f1.
All eleven workflows on that commit passed, including the nine Python
regressions and strict pinned Lean replay in run 46273865369. The
preceding milestone treats a fixed continuum torus; the present
models instead exhaust the infinite unit lattice Z^2. These two
limits are not interchangeable. In particular the interacting model
below is a sign-amplitude scalar model, not the continuum Phi^4_2
measure of the preceding milestone or a gauge theory.

## 1. Massive Gaussian thermodynamic limit

On the square lattice let A be nearest-neighbor adjacency and
L=(mu+4)I-A with squared mass mu>0. Since ||A||<=4, L is
strictly positive and its inverse exists on ell^2. Its Green
kernel is

    G(x,y)=sum_(n>=0) (A^n)(x,y)/(mu+4)^(n+1).

Here (A^n)(x,y) counts n-step walks. In a finite square with zero
Dirichlet exterior, restrict adjacency to the square; the same
formula counts walks that never leave. The implementation computes
each retained walk count exactly by dynamic programming, up to
64 steps. With q=4/(mu+4)<1 and Manhattan distance d(x,y),
the omitted tail after step M is at most

    q^max(M+1,d(x,y))/mu.

The full and killed covariances are bounded by q^d/mu. A walk
from x to y that exits [-R,R]^2 has length at least
2(R+1)-||x||_infty-||y||_infty. Hence the covariance difference
is nonnegative entrywise and bounded by q raised to the maximum
of this length and d, divided by mu. This gives quantitative
boundary convergence for fixed sites as R increases. Positive
definiteness follows from positivity of the inverse operator;
consistent Gaussian cylinders construct the infinite-lattice law.
Gaussian Wick pairing and covariance convergence imply convergence
of every fixed finite polynomial moment. Diagonal covariance is
at most 1/mu, giving uniform Gaussian moments independent of
volume. Also q^d<=exp(-(1-q)d), giving exponential covariance decay.
No spatial mesh tends to zero in this construction.

## 2. Interacting scalar thermodynamic limit

Let the reference scalar at each vertex be X=S R, with S uniform
on {-1,+1}, and R an independent exponential random variable of
rate one. Thus the reference density on R is exp(-|x|)/2.
For each nearest-neighbor edge use the weight

    1+r S_i S_j, 0<=r<1.

The law has continuous, unbounded scalar values. Its interaction
depends only on signs, so the magnitudes remain independent under
every finite Gibbs law and in its infinite-volume limit. The sign
sector is exactly the ferromagnetic Ising model with tanh J=r.
It is not the conventional scalar gradient action or a discretized
quartic interaction. This choice permits explicit exact moments
and volume-uniform estimates without assuming continuum control.

In a free finite rectangle expand the bond weights. Haar averaging
the signs leaves precisely subsets of bonds having even degree at
every vertex. For an inserted product of signs the surviving
subsets instead have the specified odd-degree vertex mask.
The implementation uses a dynamic program indexed by this mask,
with a cap of 16 vertices. The denominator is the sum of r^|S|
over even subsets. The numerator for a product of powers of X
is the corresponding parity numerator times the independent
magnitude factor product_i d_i!, where d_i is the total power
at site i. This includes repeated insertions and exact vanishing
of odd total moments. In particular E|X_i|^p=p! for integral
p>=0 uniformly in volume and boundary sign conditions.

For the conditional sign law at a vertex, its mean is tanh of
the local field. Flipping one neighboring sign changes this field
from h-J to h+J. Its conditional TV change is at most tanh J=r:
the maximum difference of the two means divided by two occurs
at h=0. Removing a neighbor changes the field by at most J and
has no larger effect. Thus the Dobrushin influence matrix has
row sum at most a=4r. When a<1, the classical Dobrushin comparison
and uniqueness theorem applies. The path expansion of (I-C)^-1
has row tail at distance d bounded by a^d/(1-a). For local support
of size s at distance d from the exterior, the joint marginal TV
difference between free boundary and any fixed exterior, including
the infinite Gibbs law, is at most min(1,s a^d/(1-a)). The
boundary perturbation enters through the missing neighbor bonds,
so the first path reaching the exterior has at least d steps.
The infinite law is unique and invariant under lattice translations,
reflections and global sign flip. The same bound applies to the
scalar marginal by the common independent magnitudes. Polynomial
moment comparison is achieved by integrating out magnitudes first:
the resulting sign function has oscillation at most twice the
factor product_i d_i!, making the moment error at most that
oscillation times the local TV bound. The engine computes the
actual distance to the exterior and returns a rational enclosure
of the infinite-volume moment.

For bounded local observables F,G on supports separated by d>=1,
conditioning on the support of G and using the same comparison
gives

    |Cov(F,G)| <= osc(F) osc(G) min(1,s a^d/(1-a)),

where s is the first support size. Independent magnitudes can be
averaged out for disjoint supports. For scalar two-point functions
at distinct sites, the unit mean magnitudes reduce the expectation
to the centered sign correlation, so the bound with oscillations
two and two applies. The code caps this bound at one. In addition,
all local polynomial correlations on disjoint supports reduce to
bounded sign correlations with factorial prefactors. The
Dobrushin theorem is a classical dependency; the code checks
the sufficient constants and evaluates the resulting moduli.

## 3. Reflection and lattice spectral gap

Use the first lattice axis as Euclidean time. The temporal bond
kernel on one sign is (1+r ss')/2, with eigenvalues 1 and r
in the uniform sign basis. On a spatial strip it is a product
kernel, positive semidefinite, with character eigenvalues
r^|mask|. The spatial bond weight is positive diagonal. For two
time slices the normalized partition is D^T K D/2^width, with D
the vector of spatial weights. Reflected sign-character tests
have Gram matrix W^T K W/(2^width Z), where the columns of W
are D times the corresponding characters. The engine computes
the full rational Gram and its PSD witness, including dependent
columns, and independently checks the slab partition by parity
expansion. Width is capped at four.

The same product-kernel argument proves bond reflection positivity
on reflection-symmetric finite boxes: integrate the two halves
to obtain a common boundary function and its positive kernel form.
Site reflection follows by conditioning on the shared slice.
Independent magnitudes factor across bonds, or are conditioned
on at a shared site. Both forms pass to the infinite-volume law
for bounded cylinder tests by local marginal convergence.
The standard discrete-time reflection-positive reconstruction
theorem then supplies a positive self-adjoint contraction T
implementing one unit of time translation, with invariant vacuum.
For any local positive-time cylinder F, subtract its expectation.
The matrix coefficient <[F],T^n[F]> is a connected Euclidean
correlation between reflected and shifted supports. Their
separation grows at least as n, so the above bound is C_F a^n
for n>=1, with finite C_F. By positivity and the spectral theorem,
the spectral measure of each such centered vector is supported
in [0,a] (any positive mass above a contradicts the bound).
The centered local vectors are dense in the vacuum orthogonal
complement, giving ||T|| there <=a and uniqueness of the vacuum.
For 0<a<1 the Hamiltonian -log T on the positive spectral
subspace therefore has gap >=-log a>=1-a. Null modes are excluded
from the logarithm; when a=0 the centered transfer is zero.
The returned rational 1-a is a sufficient fixed-unit-lattice
decay/gap bound, not a physical continuum mass gap. The reflection
reconstruction and spectral theorem are documented external
dependencies rather than fully mechanized proofs.

## 4. Even-bond polymer expansion and pressure

A nonempty even-degree bond subset decomposes uniquely into its
vertex-connected components. Regard each such component as a
polymer with activity r^k for k bonds. Distinct components are
compatible iff vertex-disjoint. The partition function is the
hard-core polymer partition. On the square lattice the line graph
of bonds has maximum degree six. An anchored connected k-bond
set is encoded by a deterministic depth-first traversal of a
spanning tree, so at most 6^(2(k-1)) sets are possible. A nonempty
even component has at least four bonds (a square). With
exp(2k)<=9^k, the sum of activities weighted by exp(2k) over
polymers anchored at one bond is bounded by

    S=9r (324r)^3/(1-324r)

when 324r<1. A polymer with k bonds has at most 7k anchor
bonds in its closed adjacency neighborhood. Therefore 7S<=1
is a sufficient Kotecky-Preiss condition with size function k and
additional exponential size weight k. The classical weighted KP
theorem gives absolute convergence of the log partition cluster
series uniformly in volume, including anchored cluster control.
The implementation returns the geometric tail of anchored
weighted activities at a specified minimum size, not an explicit
enumeration of all log clusters. Failure of the sufficient
criterion is inconclusive, not evidence of divergence.

A separate pressure certificate works at any 0<=r<1. In an L by L
block define p_L=log Z_L/L^2. Tile a much larger square with such
blocks and discard the crossing bonds. The discarded bonds per
site have limiting upper bound 2/L; leftover strips are negligible
at fixed L as the large side tends to infinity. Since each factor
lies between 1-r and 1+r, the absolute logarithmic error per
discarded bond is at most r/(1-r). Thus limsup and liminf of the
large-square pressures are both within 2r/[L(1-r)] of p_L.
Let L tend to infinity in this inequality to show the
thermodynamic pressure exists. The numerical routine evaluates
p_L using rational log intervals and exact finite partition for
L<=4, returning the stated interval for the infinite pressure.
The analytic argument allows arbitrary L; the numerical cap does
not. These are normalized reference-measure pressures.

## Verification and limitations

Three modules, nine regression methods and six supporting Lean
contracts are integrated into pinned Lean 4.14.0 / Mathlib replay
with strict warnings and sorryAx rejection. Tests cover exact
walk coefficients, killed boundaries, interacting moments and
parity constraints, thermodynamic comparison, reflection Gram,
polymer sufficient criteria, pressure, and forged certificates.
Lean verifies supporting elementary arithmetic, not the full
Gaussian measure, Dobrushin, KP or reflection reconstruction
theorems. All seven TGA tracks retain zero canonical promotions.
The fixed-lattice models do not establish infinite-volume
continuum Phi^4_2, coupled UV and volume limits, relativistic
reconstruction, interacting non-Abelian gauge measures, or a
four-dimensional physical Yang-Mills mass gap.

Run:
    python -m unittest discover -s tests -p 'test_infinite_volume_cluster.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/InfiniteVolumeCluster.lean
