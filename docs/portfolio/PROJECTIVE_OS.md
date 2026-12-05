# Projective probability, distribution-valued limits and reflection reconstruction

## Audit and scope

PR #420 repaired pinned workflow 46208138022 and PR #422 repaired
pinned workflow 46208142478 passed, as did all their other workflows.
PR #424's Python weak-coupling regression step passed in 46208438847;
its final pinned Lean replay was still running at audit. This branch
is stacked on #424. The audit inspected product_topology.py,
weak_compactness.py, euclidean_gaussian.py, quantum_transfer.py,
operator_states.py and rational_cohomology.py. The preceding
finite transfer and Gaussian models alone do not reconstruct an
interacting continuum relativistic field.

## 1. Consistent cylinder laws

A finite alphabet is {0,...,n-1}. A sparse prefix law of length k
lists distinct words with strictly positive rational probabilities;
omitted words have mass zero. The sum must be one. The audit verifies
each consecutive prefix projection by summing over the last
coordinate, starting with the unit mass on the empty word.
Composition of projections then proves consistency for all supplied
prefix levels. Arbitrary ordered subsets of coordinates can also
be marginalized by direct summation. Finite consistency does not
check any unrepresented future level.

An explicit infinite family is given by an initial distribution p
and a row-stochastic rational matrix T. For natural times
t_0<...<t_k and labels x_0,...,x_k, the cylinder probability is

    (p T^t_0)[x_0] prod_{i=1}^k (T^(t_i-t_(i-1)))[x_(i-1),x_i].

Nonnegativity and normalization follow from stochasticity.
Deletion of an interior coordinate follows from matrix
multiplication T^a T^b=T^(a+b); deletion of the last uses the
row sum, and deletion of the first uses p T^a T^b=p T^(a+b).
The engine independently sums over any inserted time and compares
with the original cylinder. The mathematical formula, unlike an
arbitrary finite audit, supplies every finite-dimensional law.
The classical countable Kolmogorov extension theorem therefore
gives a probability measure on the countable product alphabet.
This theorem is a documented dependency, not a new Lean
formalization. Stationarity and detailed balance are checked
separately, not inferred from stochasticity.

## 2. White noise as a distribution-valued random field

On the circle with normalized Haar measure use the real
orthonormal Fourier basis: constant, sqrt(2)cos(kx), sqrt(2)sin(kx)
for positive k. Let all coefficients be independent standard
real Gaussians on a countable product probability space.
The projection W_N retains frequencies at most N.

For finite Fourier test functions f_i, the exact covariance
of <W_N,f_i> is the Gram matrix of truncated coefficients.
The limit covariance is the full coefficient Gram matrix;
their difference is the Gram matrix of omitted coefficients.
Both positivity witnesses are replayed by exact LDL^T.
Gaussian finite-dimensional distributions are determined by
these covariances. The equal sine/cosine variances make the law
invariant under circle translations and reflections; this is
spatial symmetry of scalar white noise, not spacetime OS
reflection positivity for an interacting gauge measure.

Use the Sobolev squared norm with weights (1+k^2)^s. Then

    E ||W_N||_(H^-1)^2 <= 1+2 sum_{k>=1} k^-2 <= 5.

The last bound uses the integral comparison sum k^-2<=2.
Monotone convergence gives the same expectation for the full
coefficient sequence, which belongs to H^-1 almost surely.
The closed H^-1 ball of squared radius R is compact in H^-2:
its projection on frequencies <=N is bounded finite-dimensional,
and its H^-2 squared tail is bounded by R/(1+(N+1)^2).
The ball is H^-2 closed by lower semicontinuity of the stronger
norm, so total boundedness and completeness give compactness.
For exception probability e in (0,1), choose R=5/e.
Markov's inequality gives uniform probability at least 1-e
in that compact set, hence Prokhorov tightness on H^-2.

Coupling the projections and limit by the same Gaussian
coefficients gives

    E ||W-W_N||_(H^-2)^2 <= 2/(3 N^3), N>=1.

This follows by the integral comparison of sum_{k>N} k^-4.
For any Lipschitz test of constant L on H^-2, the squared
expectation-error upper bound is 2 L^2/(3 N^3).
In particular the laws converge weakly, with quantitative
bounded-Lipschitz control. This is an explicit Gaussian
distribution-valued continuum construction under classical
probability and Fourier Hilbert-space facts, not a proof of
tightness for arbitrary lattice gauge laws.

## 3. Reflection forms, Hilbert-space quotient and gap transfer

Let G be a real symmetric positive semidefinite Gram form on a
finite list of observables, first observable the normalized
vacuum. Let H be the symmetric one-step transfer form with
first row equal to that of G. Put P=G[:,0] G[0,:], the rank-one
vacuum form. Require

    G>=0, Q=G-P>=0, K=H-P>=0, K<=r Q, 0<=r<1.

All four positive semidefinite conditions are checked by exact
LDL^T witnesses. Domination and Cauchy-Schwarz for positive
forms ensure null vectors of G are also null for H. A basis
of the quotient is selected using Gram pivot columns.
Let B be the corresponding principal Gram matrix, and C
the coordinates of the original observables in that basis.
Solve for C by exact rational elimination, and solve B T=H_B
for the compressed transfer operator T. Independently check

    C^T B C=G, C^T H_B C=H.

This gives a finite Hilbert quotient with positive self-adjoint
transfer in metric B, unique vacuum and excited spectrum
bounded by r. A finite span need not be invariant under
the original time evolution, so the compressed operator
need not reproduce higher time correlations. Zero transfer
eigenvalues cannot be assigned a finite logarithmic energy
without an appropriate positive-sector construction.

For a common set of observables, suppose every finite Gram and
transfer matrix converges entrywise, preserves the normalized
vacuum, and satisfies the same excited-rate inequality with
r<1. For a fixed coefficient vector c, entry error <=delta
implies absolute quadratic error <=delta ||c||_1^2. Thus the
positive forms and common upper rate inequality pass to the
limit on every finite linear combination. On the quotient of
the consistent full observable algebra and its Hilbert
completion, the dominated transfer form defines a bounded
positive operator by the Riesz representation theorem, assuming
the required globally consistent forms are supplied. A genuine
strongly continuous self-adjoint contraction semigroup requires
additional time-composition and continuity hypotheses. When
these are proved and the vacuum is unique, a uniform bound at
physical time h implies generator gap at least -log(r)/h
for 0<r<1, hence >=(1-r)/h. Neither all-index convergence nor
time consistency is inferred from finite matrix samples.

## 4. Explicit infinite spectral benchmark

On R vacuum direct sum l2(j>=1), let the discrete transfer have
eigenvalues 1 on the vacuum and r^j on excited basis vectors,
0<r<1. Choose f_j=2^(-j/2) in the excited subspace and insert
T^t f at nonnegative integer times t. The Gram entry for times
s,t is

    sum_{j>=1} 2^-j r^(j(s+t)) = r^(s+t)/(2-r^(s+t)).

The transfer entry shifts s+t by one. Truncating j<=N gives
exact rational finite sums and entry errors <=2^-N. Include
the vacuum separately and verify both the truncated and limiting
Gram quotient. The full excited rate is bounded by r for all
N and for the infinite diagonal operator. Here the actual
continuous-time semigroup is independently given by
T(u)e_j=r^(j*u/h)e_j, u>=0, vacuum fixed. Strong continuity
follows by dominated convergence on l2; the nonnegative
self-adjoint diagonal generator has energies j*(-log r)/h.
It has positive physical gap >=(1-r)/h. This is a genuine
infinite-dimensional diagonal quantum-mechanical model,
not a relativistic Schwinger field reconstruction or a
four-dimensional Yang-Mills mass gap.

## 5. Verification and remaining gaps

Three engines, twelve regression methods and eight separate
Lean contracts are integrated with the pinned Lean 4.14.0 /
Mathlib revision 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84.
Strict warning and axiom inspection rejects sorryAx. Tests
cover inconsistent marginals, coordinate permutation, nonstationary
chains, zero cylinders, singular covariance, uniform compact
containment, mean-square tail tolerances, nonorthogonal quotient
coordinates, excessive excited rates, null-vector violations,
infinite diagonal limits and forged claims. The Lean contracts
check finite sums, scalar probability and tail inequalities,
actual filter-limit order inequalities, null domination and gap
positivity. They do not formalize the full extension theorem,
Prokhorov theorem, Gaussian construction or continuum OS theorem.

The seven-track TGA overlay and source fingerprints are updated
without changing canonical proof states. The actual four-dimensional
interacting gauge field requires a common continuum carrier,
tightness and nontriviality, all Euclidean and OS axioms with
distribution regularity, compatible time reconstruction and a
uniform physical spectral gap. These remain open, as does full
Python-to-Lean refinement. No Millennium Prize solution is claimed.

Run:

```sh
python -m unittest discover -s tests -p 'test_projective_os.py' -v
# In pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/ProjectiveOS.lean
```
