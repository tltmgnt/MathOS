# Constructive scalar Schwinger functions and continuum time

## Scope and audit

This milestone extends PR #471 at d60af8ad2a9d306a1b7e581720c80f9ca83a181d.
Its nine Python weak-coupling regressions passed in pinned run
46272266172 at initial audit. Final Lean replay and two other
workflows were still pending. New verification is independent.
The interacting example below is a scalar quartic oscillator in
one Euclidean time dimension, not a relativistic field in spatial
dimensions or a non-Abelian gauge measure.

## 1. Actual tilted Gaussian path measure

Let X be the stationary real Ornstein-Uhlenbeck process of variance
one and covariance exp(-m|s-t|), m>0. It has continuous paths and
the Markov property. On [-T,T] define the nonnegative interaction

    V(x)=(x^2-3)^2 = :x^4: + 6,
    :x^4: = x^4-6x^2+3.

The constant shift leaves the normalized Gibbs measure unchanged.
For coupling lambda>=0 let W=exp(-lambda integral V(X_t) dt).
This weight is in (0,1] almost surely, so Z=E W is positive.
The tilted probability is W/Z times the stationary OU law.
The trapezoidal cutoff uses N equal steps per half-window, endpoints
of weight h/2 and interior nodes of weight h, h=T/N.
Call its weight W_N and normalization Z_N. Both are genuine
nonnegative path densities. They are invariant under reflection
t -> -t and under simultaneous field sign reversal.

Since E V(X)=6, Jensen gives a common lower bound
z=exp(-12 lambda T) for Z and all Z_N. The fourth Hermite chaos
identity E[:X_s^4::X_t^4:]=24 exp(-4m|s-t|) yields

    E|V(X_s)-V(X_t)|^2
      =48(1-exp(-4m|s-t|)) <=192m|s-t|.

This follows from the classical Gaussian generating function or
Wick pairing, not from a simulation. Minkowski applied separately
to each trapezoid gives an L2 error at most
2T lambda sqrt(192 m h) for the action. The exponential is
1-Lipschitz on nonnegative arguments; thus
||W-W_N||_2 <= min(1,2T lambda sqrt(192 m h)).
For a product F of d field values, generalized Holder gives
E |F|^2 <= (2d-1)!!, even for repeated or correlated times.
The normalized Schwinger expectation difference is at most

    2 sqrt((2d-1)!!) ||W-W_N||_2 / z^2.

Indeed subtract the two quotients, use Cauchy-Schwarz for the
numerator difference and the common Jensen lower bound for the
denominators. The empty product is exactly one. This is a
quantitative fixed-window time-cutoff removal for every fixed
finite polynomial insertion, with an explicit O(sqrt(h)) error.
The density itself converges in L1 with the analogous bound
for the normalized weights (use the proof for any bounded test).
No spatial ultraviolet divergence or renormalization of a
distribution-valued field is being removed here.

## 2. Uniform path tightness and reflection positivity

All the tilted measures are dominated by z^-1 times the reference
OU measure, uniformly in N. An explicit compact-set estimate uses
dyadic increments: at level n there are 2^n intervals of length
2T*2^-n. The fourth Gaussian increment moment is at most
12 m^2 (2T)^2 2^(-2n). Markov and a union bound with threshold
L*2^(-n/8) give a level failure probability bounded by
12 m^2 (2T)^2 L^-4 2^(-n/2). Summing over all levels gives
at most 48 m^2 (2T)^2/L^4. The event |X(-T)|<=R fails with
probability at most R^-2. Divide the sum by z for all tilted laws.
The closed set of continuous paths obeying the initial bound and
all dyadic increment constraints is compact by Arzela-Ascoli:
for distance <=2T*2^-n the modulus is bounded by
33 L*2^(-n/8), by dyadic chaining and 2^-1/8<15/16.
This is uniform tightness on a fixed finite continuous time window,
not tightness in four-dimensional distribution spaces.

For a polynomial F of nonnegative time fields, conditional
independence of the two OU halves given X_0 gives

    E[(theta F) F W]
       = E[ (E[F W_+ | X_0])^2 ] >= 0,

where W_+ is the positive-half interaction factor. The central
node weight in a discrete trapezoid is split equally between
the halves. The same factorization proves cutoff positivity
and the continuous identity. Normalization is positive.
For a finite linear combination of monomials the code sums
the pairwise Schwinger error bounds weighted by absolute
coefficient products, bounding the difference of reflected
quadratic forms. Thus positivity survives time-cutoff removal;
no finite collection of moment matrices is treated as proof
of all axioms. Complex polynomials use the conjugate-reflection
version, with the conditional squared absolute value.

## 3. Interval Schwinger integration

For a finite symmetric trapezoidal mesh the joint law has
initial standard Gaussian density and transition density
N(r x, 1-r^2), r=exp(-m h). Divide [-R,R] into equal cells.
Use rational interval arithmetic to enclose the Gaussian
densities on each cell and each consecutive cell pair, including
the exact variance interval and the normalizing square root.
Multiply by local interval enclosures of the interaction weight
and the monomial insertion, and propagate the cell integrals
by the Markov chain. The interval recurrence is equivalent
to summing bounds on all rectangular cell products, without
requiring enumeration of exponentially many full paths.
The signed numerator is handled by general interval products.
The finite mesh cap is eight subdivisions per half and 48 bins.

Under the reference law the probability of any sampled node
outside [-R,R] is at most min(1,2(2N+1) exp(-R^2/2)) by Gaussian
Chernoff and a union bound. The cutoff partition tail is at most
this probability; the monomial numerator tail is at most
sqrt((2d-1)!! times this probability). Combine the partition
with Jensen, form the interval quotient, and add the independent
time-cutoff error to enclose the actual finite-window continuum
moment. Both discrete and continuous moments also satisfy their
own Holder/Jensen bounds. Odd total degree gives exactly zero
by field sign symmetry. The empty insertion gives one. Intervals
can be wide; no claimed accuracy is inferred from the use of
rational arithmetic alone. The cell enclosures converge under
spatial quadrature refinement on a fixed finite mesh; Gaussian
tail removal and time refinement are separate limits.

## 4. Infinite-time limit and a genuine scalar Hamiltonian gap

On L2 of standard Gaussian probability, let H0 be m times the
Hermite number operator, with eigenvalues 0,m,2m,... and vacuum
1. Let H be the nonnegative closed quadratic form sum
H0+lambda V. The form domain is dense (smooth compactly supported
functions suffice); the form is closed by the usual sum-of-positive
closed-forms argument. Its embedding into L2 is compact because
the form norm controls that of H0, which has compact resolvent.
The classical representation theorem gives a self-adjoint operator.
Feynman-Kac identifies the positive weighted OU kernels with e^-tH.

By the variational principle the lowest eigenvalue E0<=6 lambda
using trial vector 1. The second eigenvalue is >=m by min-max
and the nonnegative perturbation. If 6 lambda<m, the ground
state is simple and the gap Delta>=m-6 lambda is strictly
positive. Choose a normalized ground vector psi0 with nonnegative
overlap with 1 (Feynman-Kac also gives a nonnegative ground state).
The free gap gives
    alpha^2=|<1,psi0>|^2 >= 1-6 lambda/m.
After shifting the ground energy to zero,
|| e^(-BH)1 / ||e^(-BH)1|| - psi0 ||
is bounded by 2 exp(-B Delta)/alpha. The same normalized vector
occurs without the shift. With a fixed interior interval and
buffers B on both sides, bounded multiplication insertions of
norm at most one, separated by shifted semigroups, form a
contraction A. The tilted expectation equals
<v,A v>/<v,e^(-LH_shift) v>, where L is the interior length
and v is the normalized boundary vector. The denominator is
>=alpha^2, and replacing v by psi0 changes each bilinear
form by at most twice the vector error. Thus the normalized
expectation error is at most four times the vector error
divided by alpha^2 (also at most two). This proves convergence
for bounded fixed interior cylinder tests as B tends to infinity.
The ground-state transformed positive semigroup gives a stationary
reversible Markov process with one-time law psi0^2 dGaussian.
Its finite-dimensional laws are consistent by the semigroup and
ground-state identities. The limiting time reflection form
is positive. For two centered observables with L2 norm <=1
the absolute time correlation is at most exp(-t Delta), by
the spectral theorem on the vacuum orthogonal complement.

This is an actual small-coupling scalar quantum-mechanical gap
bound using classical operator and Feynman-Kac theorems, not an
assumption of an unspecified interacting gap. The code evaluates
the supporting inequalities and error moduli, not the full
operator construction in Lean. No infinite-volume convergence
for unbounded field products or spatial infinite-volume limit
is asserted by the bounded-test argument.

## 5. Assurance and remaining obligations

Three modules, nine regression methods and six supporting Lean
contracts are integrated into strict pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 with sorryAx rejection.
The contracts cover elementary Wick shift, covariance, positivity
and gap arithmetic. Gaussian existence, Markov conditional
independence, Wick identities, tightness, form sums, Feynman-Kac
and spectral reconstruction are documented classical dependencies,
not end-to-end Lean refinements. New CI must be checked.
All seven TGA tracks retain zero canonical promotions. Spatial
interacting field measures, distributional renormalization,
non-Abelian gauge fields, full relativistic OS axioms, uniform
spatial cutoff removal and the physical Yang-Mills mass gap
remain unresolved. No Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_constructive_schwinger.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/ConstructiveSchwinger.lean
