# Nonlinear PDE energy methods, regularity and continuation

## Audit and scope

This milestone builds on PR #411. The prior pinned workflows for
#404, #407 and #408 passed; #411's ten-test Python step passed and
its formal replay was running at branch creation. The targeted audit
inspected navier_stokes_engine.py (instantaneous Galerkin diagnostics),
navier_stokes_continuum.py (local Wiener contraction),
navier_stokes_continuation.py (robust slabs and global Wiener small data),
navier_stokes_vorticity.py (defect-aware enstrophy balance),
nonlinear_limit_bounds.py (conditional strong convergence) and
formal/NSContinuation.lean. The new H1 criterion is a distinct
energy argument, not a relabeling of the Wiener criterion.

## 1. Local energy identity with a nonnegative test

Use the unforced incompressible 3D Navier-Stokes convention on the
2*pi periodic torus, with normalized Haar measure. A real solenoidal
Fourier-time polynomial v is a candidate, not necessarily a solution.
Let N=(v dot grad)v, and r=partial_t v - nu Delta v + P N, where P
is Leray projection. Reconstruct the mean-zero pressure at nonzero
frequency k by p_k=i k dot N_k / |k|^2, so
N+grad p=P N. All time degrees and frequencies in the convolution
are retained, not merely the candidate's support.

With e=|v|^2/2 the checker verifies the complete identity

    partial_t e + div((e+p)v) - nu Delta e + nu|grad v|^2 = v dot r.

For a real scalar Fourier-time polynomial psi, use phi=psi^2 >=0.
Integrate in time and space, retain the temporal endpoints, and
check the integration by parts identity

    [integral e phi]_0^T + nu integral |grad v|^2 phi
    = integral e partial_t phi + integral (e+p)v dot grad phi
      + nu integral e Delta phi + integral v dot r phi.

The residual work is essential; an approximation with nonzero
residual is not an exact solution or a suitable weak solution.
The implementation checks both the full polynomial identity and
the integrated test balance, including nonnegative dissipation.
This is not the Caffarelli-Kohn-Nirenberg partial regularity theorem.

## 2. Independent periodic H1 small-data criterion

Let E(t)=||grad u(t)||_2^2 for a mean-zero solenoidal field and
D=||Delta u||_2^2. For smooth periodic fields, Fourier Cauchy-Schwarz
gives ||u||_infinity <= 8 sqrt(D): shell |k|_infinity=m has
24m^2+2 points, |k|>=m, and

    sum_{k!=0}|k|^-4 <= 26 sum_{m>=1} m^-2 <=52 <64.

The last bound follows by the integral test. The normalized Haar
convention is important. Testing NS with -Delta u gives

    (1/2) E' + nu D <= 8 sqrt(E) D.

If the supplied initial bound E0 satisfies 64 E0 < nu^2, the
rational upper bound c=(nu^2+64 E0)/(2 nu) dominates 8 sqrt(E0)
by a square inequality. The absorption gap g=nu-c is positive.
The standard continuity/bootstrap argument gives E(t)<=E0 and

    E' + 2g D <=0.

For strict bootstrap, first choose a slightly larger bound E1
still below the threshold, then obtain nonincrease and return to E0.
For zero data uniqueness gives the zero solution. Poincare gives
D>=E, hence E(t)<=E0 exp(-2gt) and integral_0^infinity D<=E0/(2g).
Use the classical local strong H1 existence and continuation theorem
on the periodic torus to conclude global strong existence. These
analytic and existence theorems are stated mathematical dependencies,
not proved by the Python checker or the new Lean declarations.

The input can be a supplied upper bound on actual H1 energy or an
exact real solenoidal finite Fourier field. The latter computes the
energy directly. Strict threshold failure is inconclusive. This is
small H1 data, not the scaling-critical H^{1/2} theorem and not
arbitrary large data or the whole-space Clay problem.

For a solution smooth up to T, the alternative estimate

    E' + nu D <= ||u||_infinity^2 E/nu

follows by Young's inequality. Thus a proved finite integral
M=integral_0^T ||u||_infinity^2 gives E(t)<=E(0) exp(M/nu) and
the classical H1 continuation criterion. The checker records this
as conditional; it cannot establish M for the actual solution.
It uses exp(x)<=2^ceil(2x) for x>=0, keeping the integer exponent
symbolic. The exact finite Fourier interpolation certificate checks
E_m^(b-a)<=E_a^(b-m) E_b^(m-a), with E_s=||u||_{H^s}^2
and integer a<m<b, by the weighted Holder inequality. No sharp
Gagliardo-Nirenberg or fractional critical embedding is asserted.

## 3. Relative energy and Gronwall stability

Let u be an actual strong solution, v a smooth solenoidal candidate,
w=u-v and y=||w||_2^2. The same bound applies to a Leray-Hopf solution
when the usual relative energy inequality is justified. Subtract the
projected equations, use transport cancellation, and obtain

    y' + 2 nu ||grad w||_2^2
      <= (1+2||grad v||_infinity) y + ||r||_2^2.

The gradient norm is majorized by the sum over Fourier coefficients
of |k|_1 times the entrywise complex l1 coefficient norm. Integrate
each time monomial exactly. The projected residual is computed at
all modes, and its squared L2 time norm is integrated exactly using
the existing vorticity pairing routine. Initial L2 mismatch I is
exact. If L bounds the integral of the gradient sup norm and R
is the residual squared integral, put A=T+2L. The integrating
factor yields y(t)<= (I+R) exp(A), and
integral ||grad w||_2^2 <= (I+R) exp(A)/(2nu).
Both use the same conservative dyadic exponent upper bound.
This is a conditional stability estimate, not a way to infer
solution existence or regularity from residual samples.

## 4. Scoped Yang-Mills dissipation

Reuse the previously checked commuting skew-matrix direction heat
flow on the flat torus. Its energy is a sum C exp(-r t), where
r=2|k|^2 and C>=0 includes the half-energy normalization and
Frobenius norm of the Lie-algebra generator. The squared time
derivative norm is the sum r C exp(-r t); integrating gives
C(1-exp(-r t)). The exact symbolic law is
E(t)+integral_0^t ||partial_t A||^2=E(0).
This is not a general nonabelian interacting Yang-Mills flow or
a gauge-regularity theorem.

## 5. Verification and TGA

Three engines, ten regression methods and seven separate Lean
contracts are wired into the existing strict pinned CI with
Lean 4.14.0 / Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84.
Tests cover exact shear residuals, nonzero pressure, spatial/time
tests, forged residual work, strict smallness boundary, large
frequencies, conditional Serrin assumptions, interpolation,
initial mismatch and exact modal dissipation. The formal file
checks algebraic absorption, Young inequalities, balance
bookkeeping, modal differentiation and Poincare absorption.
It does not kernel-check the full PDE or the Fourier algorithms.

```sh
python -m unittest discover -s tests -p 'test_pde_energy_regularity.py' -v
# In the pinned Mathlib checkout:
lake env lean -DwarningAsError=true /path/to/MathOS/formal/PDEEnergy.lean
```

The seven-track TGA overlay records scoped supporting evidence with
source fingerprints and no canonical promotions. Navier-Stokes gains
a new independent periodic H1 criterion; Yang-Mills gains a
commuting-sector dissipation audit. Poincare, Hodge, Riemann, BSD
and P vs NP get only supporting or exploratory energy and
inequality infrastructure. General large-data regularity,
scale-critical estimates, partial regularity, quantum gauge theory,
general geometry and arithmetic comparisons, and full formal
refinement remain outstanding. No Millennium Prize solution is claimed.
