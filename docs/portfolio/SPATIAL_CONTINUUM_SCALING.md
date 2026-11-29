# Spatial continuum scaling, free-field universality and physical transfer

## Scope and audit

This branch extends PR #479 at 95462a84c94798a7e6cfbc396b2a8f005208cd00.
At initial audit ten workflows passed, and the nine infinite-volume
cluster Python regressions passed in pinned run 46309937408.
Final Lean replay was still pending. The preceding models concern
a fixed lattice; here only a free massive Gaussian field is scaled
to a spatial continuum. No interacting scalar or gauge continuum
limit is inferred.

## 1. Periodic lattice dispersion and universality

Use the square torus of physical period 2*pi*L on each axis and an
odd N by N periodic lattice with physical spacing a=2*pi*L/N.
Normalize the discrete inner product so its real Fourier coordinates
are orthonormal, and identify them with the continuum orthonormal
Fourier coordinates under spectral interpolation. Odd N avoids
Nyquist ambiguities. The resolved integer labels satisfy
|k_i| <= (N-1)/2; physical momentum p_i=k_i/L. The positive
nearest-neighbor symbol on one axis is

    d_a(p)=4 sin^2(a*p/2)/a^2.

A second local positive discretization has symbol
d_a(p)+c*a^2*d_a(p)^2, c>=0. Sum the two axis symbols and
add the positive squared mass mu. The covariance is the reciprocal.
This is a positive higher-derivative stencil, not a claim that
this stencil preserves time reflection positivity.

For resolved frequencies |a*p/2|<pi/2, the elementary sine bounds
2|x|/pi <= |sin x| <= |x| give p^2/4<=d_a(p)<=p^2
(using pi<4). Also |sin x-x|<=|x|^3/6, so
0<=p^2-d_a(p)<=a^2*p^4/12.
Consequently, for the summed symbol D_c,

    D_c >= |p|^2/4,
    |D_c-|p|^2| <= (1/12+c)*a^2*sum_i p_i^4.

The resolvent identity bounds the covariance error by

    4*(1/12+c)*a^2*sum_i p_i^4/(mu+|p|^2)^2.

The code substitutes the rational upper spacing 8L/N. It also
independently encloses the sine symbol using the existing exact
rational interval and Machin pi routines and intersects the
resulting covariance with the analytic comparison bounds.
Zero frequency is exact. The finite-mode error tends to zero
quadratically in a at fixed physical momentum, for either stencil.

## 2. Actual distributional convergence at fixed torus

Set L=1 and use the normalized Haar torus convention of the
previous GFF milestone. Couple every interpolated lattice field
and the continuum field by the same independent real Gaussian
Fourier coordinates. The expected squared H^-1 error is the
weighted sum of squared differences of covariance square roots,
including omitted modes. For a,b>=0,
(sqrt(a)-sqrt(b))^2<=|a-b|. For |k|_infty<=K, the preceding
covariance bound is at most 4*(1/12+c)*(8/N)^2. The sum of
H^-1 weights is at most 1+8K, by the shell count 8r.
For higher modes use (sqrt(a)-sqrt(b))^2<=a+b, with
the lattice covariance <=4/|k|^2 and continuum <=1/|k|^2.
Thus the high-frequency contribution is at most
40 sum_(r>K) r^-3 <=20/K^2. The full bound is

    E ||phi_(N,c)-phi||_(H^-1)^2
      <=4*(1/12+c)*(8/N)^2*(1+8K)+20/K^2.

Choosing K=floor(sqrt(N)) for sufficiently large N gives a
vanishing bound. The lattice second moment is uniformly at
most 1/mu+48, by shell summation. Compact H^-1 balls in H^-2
also yield uniform distributional tightness. Both discretizations
converge to the same Gaussian random distribution, in the
stated common coupling; this is a genuine free-field universality
benchmark. The positive stencil comparison alone does not
prove interacting universality or lattice reflection positivity.
The code evaluates bounds for finite N; the analytic proof has
no numerical cap.

## 3. Joint spatial mesh and infinite-volume limit

For a real band-limited test on R^2 choose the unitary Fourier
transform f_hat(p)=h_R(p_1) h_R(p_2) with
h_R(x)=max(0,1-|x|/R), positive integral radius R.
Use physical (Lebesgue) orthonormal torus coefficients
L^-1 f_hat(k/L), consistent with periodization and the unitary
Fourier convention (2*pi)^-1 in two dimensions. This section
uses physical rather than normalized Haar test coefficients.
The continuum covariance of two such tests is

    C(f,g)=integral f_hat(p) g_hat(p)/(mu+|p|^2) dp.

The torus continuum covariance is the Riemann sum with
weight L^-2. The engine calculates this sum exactly, and
encloses both the R^2 covariance integral and lattice covariance
around it using separate analytic error bounds.

For two radii R,S put B=min(R,S). Their spectral product is
supported in [-B,B]^2, and its tent kinks are at integer
coordinates, aligned with the grid p=k/L for integral L.
Within each cell, the one-dimensional tent product h obeys
|h|<=1, |h'|<=2, |h''|<=2 (radii at least one).
The resolvent g=(mu+x^2+y^2)^-1 obeys the coordinate bounds
|g'|<=2B/mu^2 and |g''|<=2/mu^2+8B^2/mu^3.
The second coordinate derivatives of the product integrand
are bounded by

    D=2/mu+(8B+2)/mu^2+8B^2/mu^3.

Apply the composite trapezoidal bound cellwise in each
coordinate. The outer quadrature weights sum to the interval
length, and the other coordinate integral has the same
length. The combined error is <=4B^2 D/(6L^2).
Boundary samples vanish, so the ordinary full grid sum
equals the trapezoidal sum. The lattice mesh error follows
from the previous uniform resolved covariance estimate and
the nonnegative tent weights whose grid integral is at most
4B^2; it is <=16B^2*(1/12+c)*(8L/N)^2.
Thus the lattice and R^2 covariances differ by at most the
sum of the two errors, provided N>2L max(R,S) resolves
the whole support.

The analytic bound tends to zero jointly as L tends to infinity
and L/N tends to zero. Finite collections of such smeared
observables are centered Gaussian, so entrywise covariance
convergence gives joint convergence in law; Wick pairing gives
convergence of every fixed Gaussian polynomial Schwinger moment.
The finite arithmetic caps the grid radius R*L at 64 and the
number of tests at eight, but the analytic estimate is independent
of these caps. This calculation establishes joint scaling for
the specified test family only, not full distribution-space
tightness on R^2, a dense test-space extension, or an interacting
continuum Schwinger hierarchy.

## 4. Physical temporal transfer and reflection positivity

For a spatial mode with physical squared frequency w>0, write
omega=sqrt(w). On the infinite temporal lattice of step a>0,
the covariance inverse is the nearest-neighbor difference
operator -Delta_a+w. With time inner product weighted by a,
the covariance kernel satisfies the second-order difference
equation with source delta_(n,0)/a. The decaying root is

    r=(sqrt(1+(a*omega/2)^2)+a*omega/2)^(-2),
    r+r^-1=2+a^2*w.

The exact covariance at time n*a is A*r^|n|, where

    E=-log(r)/a=2 asinh(a*omega/2)/a,
    A=1/(2*omega*sqrt(1+(a*omega/2)^2)).

These formulas follow by solving the recurrence and matching
the source at n=0. The rational interval implementation
encloses the root and amplitude directly and uses analytic
energy bounds, avoiding long exact rational powers. The
integral representation of asinh gives
x/sqrt(1+x^2)<=asinh(x)<=x and asinh(x)>=x-x^3/6
for x>=0. Therefore

    0<=omega-E<=a^2*omega^3/24,
    E>=omega/sqrt(1+(a*omega/2)^2)>0.

The continuum covariance is exp(-omega*|t|)/(2*omega).
From 1-(1+x)^(-1/2)<=x/2 and Lipschitz continuity
of exp(-y) on y>=0, at t=n*a the covariance error is at
most a^2*omega/16 + t*a^2*omega^2/48. The code computes
an outward version of this bound and separate covariance
intervals. At each fixed positive frequency and fixed
physical time this is a second-order comparison.

Site reflection gives, for nonnegative time indices i,j,
the rank-one positive covariance Gram A*r^i*r^j. For an
arbitrary spatial Fourier sum/integral the reflected covariance
is a sum/integral of such nonnegative forms, whenever the
test norms are finite. The classical Gaussian reflection
positivity criterion extends covariance positivity to
polynomial and bounded cylinder observables. In continuum
time the same rank-one factor is exp(-omega*t).
For the standard spatial dispersion the minimum mode is
omega=sqrt(mu); E increases with omega, and hence the
one-particle physical gap tends to sqrt(mu) as the temporal
mesh vanishes. Free Gaussian Fock reconstruction gives the
corresponding free-field gap, a classical dependency.
No time-reflection claim is made for a higher-derivative
temporal stencil or for an interacting gauge measure.

## 5. Fixed lattice contraction versus physical energy

Suppose a normalized positive transfer has all represented
nonvacuum eigenvalues at most r<1. On its positive spectrum
the physical excitation energies obey

    E>=-log(r)/a >= (1-r)/a.

The last expression is a rational lower bound. If it
exceeds a supplied finite energy budget, no excitation in
the represented sector has energy within that budget.
A uniform strictly subunit ratio as a->0 pushes all such
energies to infinity. The free Gaussian root above instead
tends to one at the required rate. This shows why a lattice
gap bound uniform in lattice units is not automatically a
finite continuum mass gap. Applying the obstruction to a
non-Abelian lattice theory requires the ratio bound for the
same physical sectors along an actual refinement trajectory;
no such uniform bound is established here. Null transfer
modes are not assigned a finite logarithmic energy.

## 6. Verification and remaining obligations

Three engines, nine regression methods, six supporting Lean
contracts and seven-track TGA source fingerprints are included.
Pinned Lean 4.14.0 / Mathlib replay uses strict warnings and
sorryAx rejection. The elementary contracts support resolvent,
coupling, stencil, transfer-root and scaling arithmetic, not
full Gaussian measure, Fourier, quadrature or OS reconstruction
theorems. New CI must be checked independently. Canonical
claim promotions remain zero.

The missing steps include interacting spatial scaling with
renormalized couplings, tightness for general continuum
distribution tests in growing volume, non-Abelian gauge
invariant Schwinger distributions, full relativistic OS
reconstruction and a finite positive physical Yang-Mills
mass gap. No Millennium Prize proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_spatial_continuum_scaling.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/SpatialContinuumScaling.lean
