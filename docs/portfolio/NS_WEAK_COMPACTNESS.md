# Weak pressure compactness and nonlinear continuum limits

This milestone adds explicit quantitative finite-dimensional approximation
bounds for energy-bounded periodic Navier–Stokes trajectories, exact
Fourier/time-cell projection, negative-Sobolev pressure stability and
distributional momentum pairing. It documents the mathematical path
from exact Galerkin ODEs to a Leray weak solution, without asserting a
general suitable weak solution certificate or a global regularity proof.

## Uniform Galerkin budgets

On the normalized period-2*pi torus, use the real divergence-free
Fourier representation of GALERKIN_CONTINUUM.md. Let u_N be an exact
unforced symmetric orthogonal Galerkin ODE trajectory starting at
the projection of the supplied initial trigonometric polynomial.
The finite energy identity gives global ODE existence and

    sup_t ||u_N||_2^2 <= E = ||u_0||_2^2,
    integral_0^T ||grad u_N||_2^2 <= G = E/(2 nu).

For a Fourier coefficient of the tensor u_N tensor u_N, its complex
Frobenius norm is bounded by E, by the triangle inequality and
Cauchy-Schwarz for the spatial integral. The projected nonlinear
coefficient has Euclidean norm at most |k| E. The cube shell with
|k|_infinity=n>=1 contains 24 n^2+2 lattice points. Therefore

    sum_k (1+|k|^2)^(-2) <= 1 + 26 sum_(n>=1) n^(-2) <= 53 < 64.

The same constant bounds the sum of
|k|^2/(1+|k|^2)^3. The diffusion multiplier squared in H^-3 is
|k|^4/(1+|k|^2)^3<=1. Leray and spectral projections are contractions
in the Fourier Hilbert norms. Applying the squared triangle bound
to the two terms of the ODE gives

    integral_0^T ||partial_t u_N||_(H^-3)^2
        <= D = T (2 nu^2 E + 128 E^2).

The budget is uniform in N and valid for the exact Galerkin trajectories;
the code does not mistake a Taylor approximation for an ODE solution.

```python
from mathos.research import navier_stokes_weak_compactness as w
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
c = w.galerkin_compactness(u,1,2,"1/1000")
assert w.verify_galerkin_compactness(u,1,2,"1/1000",c)
```

## Quantitative space-time compactness

More generally assume a family is bounded by E, G and D as above,
with time derivatives in L2(0,T;H^-3) in the distributional sense.
The family need not satisfy Navier–Stokes. Project onto the cube of
radius N and average each retained coefficient over each of M equal
time cells of length h=T/M. This is an orthogonal projection in
spacetime L2. The omitted spatial energy is at most G/(N+1)^2.
For each retained mode, the scalar time-average Poincare bound
follows from the fundamental theorem of calculus, Cauchy-Schwarz
and averaging the difference over the cell. Its squared constant
is at most h^2. On retained modes the conversion from H^-3 to L2
squared costs at most W=(1+3N^2)^3. Consequently

    ||u - projection(u)||_(L2_t L2_x)^2
        <= G/(N+1)^2 + (T/M)^2 W D.

The checker chooses N and M by exact integer square-root arithmetic,
making each contribution at most epsilon^2/4. It returns a finite
real dimension upper bound 6(2N+1)^3 M and the projected energy bound
T E. No spatial cube or time mesh is allocated to compute this
symbolic witness, even for a very small epsilon. Finite dimensional
bounded sets are totally bounded. The approximation estimate at
arbitrarily small epsilon proves total boundedness of the family
in spacetime L2, an explicit Fourier proof of the relevant
Aubin–Lions compactness conclusion. Completeness then gives
strongly convergent subsequences. It is not an algorithm that
extracts a subsequence from an arbitrary infinite oracle.

For represented Fourier-time polynomials, field_bounds computes
exact integrated squared norms and a pointwise upper bound by
coefficient absolute majorants. project_cell evaluates any single
selected time-cell average using exact integration; it verifies
the orthogonal error identity and the cellwise approximation
inequality independently. No other cells are enumerated.

```python
c = w.project_cell(u,1,1,10**80,10**80-1)
assert w.verify_cell(u,1,1,10**80,10**80-1,c)
```

## Nonlinear tensor and pressure stability

For two real velocity fields, let d=u-v. The tensor identity
u tensor u - v tensor v = d tensor u + v tensor d gives

    ||u tensor u-v tensor v||_(L1_t L1_x)
        <= (||u||_(L2_t L2_x)+||v||_(L2_t L2_x)) ||d||_(L2_t L2_x).

Here the tensor norm is Frobenius. For each time the Fourier coefficient
of the tensor difference has Frobenius norm at most
(||u||_2+||v||_2)||d||_2. The lattice sum estimate above bounds its
H^-2 norm by eight times that quantity. If both squared velocity
norms are at most E, the squared integrated bound is

    ||u tensor u-v tensor v||_(L2_t H^-2_x)^2
        <= 256 E ||d||_(L2_t L2_x)^2.

The double Riesz tensor-to-scalar multiplier has norm one in the
same Hilbert spaces. The zero-mean pressure difference satisfies
the same squared bound. nonlinear_stability computes the complete
tensor and pressure differences, the exact negative Sobolev norms
including time cross terms, and the rational majorants. Negative
integer weights are evaluated with Fraction rather than float.

```python
c = w.nonlinear_stability(u,[],1)
assert w.verify_stability(u,[],1,64,c)
```

This is pairwise evidence, not an assertion of sequence convergence.
If a family has the uniform energy bound and converges strongly in
spacetime L2, its tensors converge strongly in spacetime L1 and its
pressures converge strongly in L2_t H^-2_x, hence distributionally.
If, additionally, the family has uniformly bounded spacetime L4
velocity, its zero-mean pressures are bounded in spacetime L2.
Weak L2 subsequential limits then coincide with the distributional
limit, giving weak L2 pressure convergence. The extra L4 assumption
does not follow from the energy bound alone in dimension three.

## Weak momentum and the continuum limit

weak_residual exactly pairs the full projected differential residual
against a real solenoidal Fourier-time polynomial test that vanishes
at both temporal endpoints. It verifies time integration by parts,
the viscous pairing and the nonlinear pairing. One test (even with
zero residual pairing) is not proof of the distributional PDE.

The uniform Galerkin budgets and compactness argument give a strong
L2 subsequence on each finite horizon. Gradients converge weakly in
L2 after subsequence extraction, and velocities weak-star in
L-infinity_t L2_x. For any fixed smooth solenoidal test, its Fourier
projection converges uniformly with the derivatives needed in the
weak formulation. The Galerkin equations tested against these
projections pass to the limit by strong L1 tensor convergence,
weak gradient convergence, strong L2 velocity convergence, and the
strong convergence of projected initial data. The resulting
distributional solution is divergence free. Non-solenoidal tests
are handled via the distributional pressure recovered from the
tensor multiplier. The energy bound and the global energy inequality
pass by weak lower semicontinuity and standard time-representative
arguments, yielding the classical Leray weak existence conclusion.
This is a documented mathematical argument, not a new result or
an executable extraction of an infinite weak solution.

For a local energy inequality one also needs an approximation
inequality with vanishing defects, sufficient convergence of local
cubic velocity flux and pressure-velocity products, and lower
semicontinuity of nonnegative weighted dissipation. For example,
strong L3 velocity and weak L^(3/2) pressure allow the pressure
product to pass when tested against a smooth cutoff; the cubic
velocity product passes by strong L3 convergence. Energy-space
interpolation with a uniform L^(10/3) spacetime bound is a standard
route from strong L2 to strong L3. A general periodic L^(3/2)
pressure multiplier bound and a vanishing local Galerkin defect
are not certified here. In particular the global Galerkin energy
identity does not by itself establish suitability of the limit.

## Assurance and limits

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_weak_compactness.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSWeakCompactness.lean
```

Six regression tests cover exact spacetime norms, uniform ODE budgets,
symbolic compactness dimensions, time-cell orthogonality, pressure
convolution stability, weak momentum pairing, tampering and invalid
inputs. Five scoped Lean contracts cover finite weighted tails,
strict error addition, tensor telescoping, squared norm sums and
comparison transitivity. They do not formalize the Fourier
compactness, weak convergence, PDE existence or local energy passage
end to end. CI must confirm execution.

There are no fixed application-level Fourier cutoff, time-cell count,
precision or polynomial degree ceilings. Finite resources and
coefficient growth remain. General suitable weak solution existence
by this specific Galerkin approximation, pressure Lp estimates,
localized defect passage, nonlinear epsilon regularity and arbitrary
data global regularity remain outstanding. No Millennium Prize
solution is claimed.
