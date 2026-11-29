# Kähler geometry, Dolbeault Laplacians and geometric analysis

## Scope and audit

This draft extends PR #450. At initial audit its Legendre family
Python regression step had passed in pinned run 46227560780;
the final Lean replay and TOPO workflow were not yet complete.
The previous flat real Fourier Hodge engine and polynomial
Riemannian jets are retained. The new complex models use exact
rational arithmetic, not floating-point spectral approximations.

## 1. Flat compact complex torus symbols

On R^(2n)/(2*pi Z)^(2n) use complex coordinates z_j=x_j+i*y_j
and the constant positive metric

    g=sum a_j (dx_j^2+dy_j^2), a_j positive rational.

Its Kähler form is sum a_j dx_j wedge dy_j, equivalently
(i/2) sum a_j dz_j wedge dbar z_j. It is closed, and the
constant metric has zero connection and curvature coefficients
in these local coordinates. The global holomorphic volume
form dz_1 wedge ... wedge dz_n is nowhere zero, so this is
an explicit compact Ricci-flat Kähler model. This does not
solve a nonlinear Calabi-Yau equation on another manifold.

For frequency k=(k_x1,k_y1,...), differentiation of exp(i k.x)
gives the exterior multiplication symbols

    partial:    sum (i*k_xj+k_yj)/2 dz_j wedge
    barpartial: sum (i*k_xj-k_yj)/2 dbar z_j wedge.

Use the ordered interleaved complex coframe dz_j,dbar z_j.
Its Hermitian squared norms are 2/a_j for each generator,
and the induced exterior basis is orthogonal. The adjoint
of wedge by a generator is contraction multiplied by its
squared norm. The adjoint of a scalar coefficient is its
complex conjugate. Thus the formal adjoints on each Fourier
mode are actual metric adjoints under normalized Haar
integration (constant volume factor cancels).

L is wedge by the Kähler form; Lambda=L* is the contraction
in reverse wedge order with conjugated coefficient. On every
basis monomial in the supplied frequency the checker verifies

    partial^2=barpartial^2=0,
    partial barpartial+barpartial partial=0,
    [Lambda,partial]=i barpartial*,
    [Lambda,barpartial]=-i partial*,
    [Lambda,L]=(n-degree) identity.

It independently forms the adjoint anticommutators defining
each Laplacian. The real de Rham symbol is
lambda=sum (k_xj^2+k_yj^2)/a_j and both complex Laplacian
symbols are lambda/2. Thus Delta_d=2 Delta_barpartial
=2 Delta_partial in this flat model. The analytic identity
for all modes follows from exterior wedge/contraction
anticommutators; replay checks every basis vector at
the specified frequency. Complex dimension is capped at four.

The real Hodge star acts on an increasing real coordinate
wedge dx_I by its complementary wedge, with coefficient

    sign(I,I^c) * product(a_j) / product_(i in I) a_floor(i/2).

This follows from the defining metric inner product and
volume identity. Multiplying the two complementary factors
verifies star squared=(-1)^(k(2n-k)). No arbitrary variable
metric star or differential operator is inferred.

## 2. Dolbeault decomposition and elliptic control

For a finite Fourier (p,q)-form, use the exact complex
coefficients and orthogonal exterior metric above. Each
nonzero frequency has Dolbeault eigenvalue ell=lambda/2>0.
Its Green image G is division by ell; the zero mode is
the harmonic projection H, with G=0 there. Compute

    alpha=H + barpartial barpartial* G
            + barpartial* barpartial G.

Check reconstruction, annihilation of the harmonic part by
both operators, closure of the exact part and coclosure of
the coexact part. Check the three pairwise Hermitian
orthogonality identities and squared norm decomposition.
The primitive and coprimitive are returned as exact forms.

The harmonic dimension is binom(n,p) binom(n,q) since only
the zero Fourier frequency is harmonic. For every nonzero
integer frequency, ell>=b=1/(2 max_j a_j). Define Sobolev
squared norm by weighting the coefficient squared norm by
(1+lambda)^s. The Green estimate follows from

    (1+lambda)/ell = 2+1/ell <= 2+1/b.

Consequently ||G alpha||_(H^(s+2))^2 <=
(2+1/b)^2 ||alpha||_(H^s)^2. The engine computes and checks
both norms for finite input. Fourier completeness and Parseval
extend this bounded decomposition and estimate to the
corresponding Hilbert spaces by density. The extension is a
classical mathematical argument, not a formalized general
elliptic regularity theorem. Inputs have at most 1024 terms
and Sobolev order at most 16. Hodge cohomology identification
uses the classical flat torus Fourier and Dolbeault theory.

## 3. Nonflat Fubini-Study chart benchmark

In an affine chart of CP^n use the standard potential
K=log(s), s=1+sum |z_j|^2. The complex Hermitian coefficient
matrix is

    G_(j,k)=partial_j partial_bar_k K
           =(s delta_(j,k)-conj(z_j) z_k)/s^2.

Write R_(j,k)=conj(z_j) z_k. It has rank at most one and
R^2=(s-1)R. Hence the inverse is s(I+R), and the determinant
is s^(-n-1). The implementation computes the determinant
by signed permutations, checks matrix inverse and Hermitian
symmetry, and records the positive lower bound 1/s^2 from
Cauchy-Schwarz: v*Rv <= (s-1)||v||^2.

In the complex Hermitian convention the Ricci form is
-i partial barpartial log det G. Using the determinant
formula for all chart coordinates gives coefficients
Ric=(n+1)G. The code checks the inverse contraction and
records the complex scalar contraction n(n+1), not the
real scalar curvature under an unspecified metric scaling.
The potential supplies the Kähler property; standard
Fubini-Study chart transition identities are classical
dependencies. The checker evaluates rational coordinates
in dimensions one through five; the symbolic formula
applies throughout the standard charts. No general
curvature solver or global metric gluing engine is claimed.

## 4. Verification and remaining obligations

Three engines, nine regression methods and six supporting
Lean contracts are integrated in pinned Lean 4.14.0 and
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84. Strict
warning and sorryAx checks apply. The Lean statements
verify supporting spectral, lower bound and metric identities,
not full complex differential geometry or end-to-end
refinement. The tests target weighted commutators, zero
modes, Hodge star signs, exact/coexact decomposition,
elliptic bounds, nonflat metrics and forged certificates.
New CI outcomes must be checked independently.

Seven-track TGA source fingerprints are updated with zero
canonical claim promotions. General compact Kähler metrics,
Dolbeault comparison, variable-coefficient elliptic estimates,
nonlinear Calabi-Yau existence, full analytic/algebraic
cohomology comparison and arbitrary algebraic cycle
realization remain outstanding. No Millennium Prize solution
is claimed.

Run:
    python -m unittest discover -s tests -p 'test_kaehler_analysis.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/KaehlerAnalysis.lean
