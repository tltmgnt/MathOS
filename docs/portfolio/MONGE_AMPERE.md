# Nonlinear Kähler geometry and Monge-Ampère certificates

## Scope and audit

This milestone builds on draft PR #455. PR #450 passed all
eleven workflows, including pinned replay 46227560780.
PR #455's nine Kähler Python regressions passed in pinned
run 46228275746 at initial audit; the final Lean replay
was still running. New verification is independent.

## 1. Exact nonlinear determinants and uniform positivity

Let X=C^n/(2*pi Z+2*pi i Z)^n, with background positive
Hermitian coefficient matrix A=diag(a_1,...,a_n). All
a_j are positive rationals. The Kähler form convention
here is i sum A_jk dz_j wedge dbar z_k. This Hermitian
normalization is stated separately from the real metric
convention of the preceding flat Kähler symbol engine.

Use a zero-mean real potential

    phi(x)=sum_k c_k cos(k.x),

independent of the imaginary coordinates, with distinct
nonzero integral frequencies modulo sign. The coefficients
are rational. The deformed matrix is

    G_t=A+(t/4) Hess_x(phi), 0<=t<=1.

Its entries are exact Laurent polynomials in exp(i*x_j);
each cosine contributes two coefficients c_k/2. The
normalized density rho_t=det(G_t)/det(A) is computed by
signed permutation products. The normalized Haar integral
is the constant Laurent coefficient, independently checked
to be one. This volume identity also follows from Stokes
and the fixed Kähler class on the compact torus.

For each normalized rank-one Hessian summand the operator
norm is bounded by |c_k| sum_j k_j^2/a_j /4, uniformly
in x. Hence for B=t sum_k |c_k| sum_j k_j^2/a_j /4<1,

    (1-B) A <= G_t <= (1+B) A
    (1-B)^n <= rho_t <= (1+B)^n.

This is a sufficient positivity budget, not a necessary
condition. Failure of the budget rejects the certificate
rather than declaring the actual metric indefinite.
All bounds are global in x; there is no spatial sampling.

The determinant derivative in direction psi is computed
both by row multilinearity and by signed cofactors, using
the same exact rational Laurent ring, and the two results
must agree. Jacobi's formula yields

    D log det(G_t)[psi] = tr(G_t^(-1) Hess_x(psi)/4).

The eigenvalues of the background-normalized inverse lie
in [1/(1+B),1/(1-B)]. The eigenvalues of the adjugate of
the relative metric lie in [(1-B)^(n-1),(1+B)^(n-1)].
These are uniform ellipticity bounds, not a full
variable-coefficient Schauder estimate. The derivative
has zero mean, consistently with fixed-class volume.
Caps: n<=4, 24 cosine terms per input, frequency coordinates
of magnitude <=64 and at most 100000 stored Laurent terms
per product. There is no general runtime guarantee.

## 2. Explicit separable continuity path

For every axis choose an integer frequency k_j>=1 and
rational amplitude |b_j|<1. Prescribe the density

    rho_t(x)=product_j (1+t*b_j*cos(k_j*x_j)).

The exact zero-mean solution is

    phi_t(x)=-4*t*sum_j a_j*b_j*cos(k_j*x_j)/k_j^2.

The diagonal metric coefficients are a_j times the
corresponding density factors; off-diagonal entries vanish.
Independent Laurent determinant multiplication verifies
the solution. The product density has mean one. The
entire path is uniformly positive with lower relative
bound min_j(1-|b_j|)>0 and upper bound max_j(1+|b_j|).
The uniform C0 potential bound is sum_j 4*a_j*|b_j|/k_j^2.
This path permits amplitudes whose sum exceeds the
coupled-model sufficient positivity budget. The density
path is a product of affine factors, not the affine
interpolation of an arbitrary coupled target density.
It is an explicit family of solutions, not a proof of
openness or closedness in the general continuity method.

Write u=t*b_j and c=cos(k_j*x_j). The Ricci coefficient
for the j-th factor, from -partial_z partial_bar_z log det G,
is

    R_j=k_j^2*(u*c+u^2)/(4*(1+u*c)^2).

The engine derives it independently from the log second
derivative using the squared first derivative
k_j^2*u^2*(1-c^2), and checks the uniform absolute bound

    |R_j| <= k_j^2*(|u|+u^2)/(4*(1-|u|)^2).

It evaluates rational cosine phases, returns the metric
and Ricci diagonal and the complex scalar contraction.
The path is globally Ricci-flat exactly when all t*b_j
vanish: if u is nonzero, the coefficient is nonzero at
c=1. The Ricci-flat endpoint is the original flat metric;
the general nonflat solutions have prescribed volume but
are not Ricci-flat Calabi-Yau metrics.

## 3. Cofactor energy and quantitative uniqueness

Take two cosine potentials phi,psi in the strict
positivity model with endpoint budgets bounded by B<1.
The interpolating matrices are positive with the same
relative bounds by convexity. Set w=phi-psi and
f=rho_phi-rho_psi, both of mean zero. The fundamental
theorem of calculus for the determinant gives

    f=(1/4) sum_ij C_ij partial_i partial_j w,

where C is the integral, along the straight segment of
metrics, of the real symmetric cofactor matrix divided
by det A. The cofactor of a Hessian plus a constant matrix
is divergence-free in x. One can see this by expressing
the constant as a Hessian of a quadratic polynomial
locally and pairing terms of the alternating determinant
formula using equality of mixed third derivatives.
Thus periodic integration by parts gives

    E=-integral w*f = (1/4) integral grad(w)^T C grad(w)
      >= beta/4 * ||grad w||_(A^-1)^2,

where beta=(1-B)^(n-1)>0. This follows from the normalized
adjugate bound in section 1, transformed by A^(-1/2).
Integrals use normalized Haar measure. Parseval computes
the represented quantities exactly, with no quadrature.
The nonzero integral frequencies give the Poincare bound

    ||w||_2^2 <= max_j a_j * ||grad w||_(A^-1)^2.

Cauchy-Schwarz then yields

    ||w||_2 <= (4 max_j a_j / beta) ||f||_2.

The checker verifies the squared inequality and energy
and gradient bounds independently by rational Fourier
arithmetic. In particular equal densities force equal
zero-mean potentials within the represented class.
This supplies an a posteriori stability bound between
two already positive potentials; it does not prove
existence for a general prescribed density, compactness
in higher norms or convergence of an arbitrary solver.

## 4. Assurance and remaining gaps

Three engines, nine regression methods and six supporting
Lean contracts are integrated into pinned Lean 4.14.0 and
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 with strict
warning and sorryAx checks. Contracts cover elementary
determinant, positivity, Ricci numerator and residual
identities, not complete formalization of the analytic
cofactor and integration-by-parts theorem. Regressions
target coupled cross modes, exact linearization, positivity
rejection, separable solutions beyond the coupled sufficient
budget, Ricci variation, energy bounds, uniqueness and
forged certificates. New CI outcomes must be checked.

Seven-track TGA relevance and source fingerprints are
updated; zero canonical claims are promoted. General
compact Kähler Monge-Ampère existence, the nonlinear
continuity method, higher a priori estimates and nonlinear
compactness, general Calabi-Yau metric reconstruction and
arbitrary cycle realization remain open implementation
obligations. No Millennium Prize solution is claimed.

Run:
    python -m unittest discover -s tests -p 'test_monge_ampere.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/MongeAmpere.lean
