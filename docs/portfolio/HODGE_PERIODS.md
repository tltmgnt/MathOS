# Mixed Tate filtrations, projective K0 and elliptic period comparison

## Audit and scope

PR #442 passed all eleven workflows, including pinned Mathlib run
46225545755. PR #445 passed its nine derived/motivic Python regressions
in 46226062142 and the other ten workflows at initial audit; final
Lean replay was still in progress. This draft builds on #445 without
merging it. New verification is independent.

## 1. Rational mixed Tate flags

A rational vector space V with chosen basis and Tate indices
w_i in 0..4 carries the increasing weight filtration W_{2p}
spanned by coordinates with w_i<=p, with odd weights equal to
the preceding even weight. The decreasing Hodge filtration
F^q is specified by independent rational columns, complexified
to V_C; F^0=V_C and F^5=0. Check nestedness by exact ranks.
For every p and q compute the induced dimension on Gr^W_{2p}:

    dim F^q Gr^W_{2p}
      = dim(F^q intersect W_{2p}) - dim(F^q intersect W_{2p-2}).

An intersection dimension is obtained by the rank of joined
column spaces. Require that the induced filtration be full for
q<=p and zero otherwise. This is precisely purity of type
(p,p) on that graded piece: conjugation preserves the rational
flag and the whole piece is of the required type. This special
model permits flags not coordinate-aligned with W, but rational
Hodge flags do not represent all mixed Tate extensions over C.
No arbitrary complex mixed Hodge structure is constructed.

For a rational map, check that it preserves both filtrations.
At each step, compare dim f(F^q V) with
dim(im f intersect F^q V'), and analogously for W. Containment
was already checked, so equality is exactly strictness. The
engine reports these dimensions rather than simply assuming
the general strictness theorem for mixed Hodge structures.
This is linear algebra, not a geometric construction of the
mixed Hodge structure of a singular variety.

## 2. Projective-product K0 and Riemann-Roch

For X=product P^{d_i}, use the classical projective bundle
formula for algebraic K0:

    K0(X)=Z[u_i]/(u_i^(d_i+1)), u_i=[O(1)_i]-1.

A monomial in the u_i represents a virtual bundle class.
The engine reduces sparse integral polynomials by the
nilpotence relations. Negative powers of the line class
1+u_i are computed by the generalized binomial theorem
truncated at degree d_i. Thus all integral multidegrees
within the resource limits are supported. Tensor multiplication
is ring multiplication. This is not a resolution algorithm
for arbitrary coherent sheaves or a computation of higher K groups.

The rational Chern character sends u_i to exp(h_i)-1 in
the known projective-product Chow ring. Compute the finite
Taylor polynomials exactly and verify multiplicativity.
The Euler sequence gives the tangent K-class of P^d_i as
(d_i+1)[O(1)]-[O], so the Todd class is

    Td(X)=product_i (h_i/(1-exp(-h_i)))^(d_i+1).

Compute the inverse series of (1-exp(-h))/h recursively
in rational arithmetic, then multiply and truncate. The
Hirzebruch-Riemann-Roch integral is the top coefficient
of ch(a) Td(X), using degree one for the point monomial.

Independently, expand each u_i^j as an alternating
binomial sum of O(k) and use the projective-space line
cohomology Euler characteristic binom(d_i+k,d_i).
The Kunneth theorem multiplies Euler characteristics
for external products, and additivity applies to virtual
classes. Compare the resulting integer with the top
coefficient. Thus the two computations share the classical
ring and line cohomology inputs but use different arithmetic.
This verifies HRR in the represented ring, not a general
proof of Grothendieck-Riemann-Roch. Bounds follow the existing
projective Chow engine (six factors, total dimension <=16,
at most 256 ring monomials) and polynomial parser limits.

## 3. Elliptic Betti-de Rham periods

For the supported odd positive squarefree congruent curves
E_d: y^2=x^3-d^2*x, use classical Weierstrass uniformization

    x=wp(z), y=wp'(z)/2.

The invariants are g2=4d^2 and g3=0. The lattice is square:
a positive real primitive period w and imaginary period i*w.
The previously implemented total real period is twice w,
because E_d(R) has two components. The AGM engine gives
w=pi/AGM(sqrt(2d),sqrt(d)) with rational interval bounds.

The differentials dx/(2y) and x dx/(2y) are the classical
basis of algebraic de Rham H^1 (the second is of the second
kind, represented modulo exact forms). In the uniformization
they are dz and wp(z) dz. Let e denote the real quasi-period
of the Weierstrass zeta function for translation by w.
Square symmetry gives quasi-period -i*e for translation by
i*w. The Legendre relation e*i*w-(-i*e)*w=2*pi*i therefore
gives e=pi/w. Since zeta'=-wp, the period matrix, with rows
differentials and columns cycles, is

    [ w       i*w ]
    [ -e      i*e ].

Its determinant is 2*pi*i. The code encloses the actual
entries via the AGM period and Machin pi intervals, checks
the determinant enclosure against the Legendre value, and
certifies nonvanishing if the lower imaginary bound is
positive. The exact identity follows from the classical
Legendre relation, not from overlapping intervals.
Uniformization, the algebraic de Rham basis and comparison
theorem are documented dependencies. No general period
integration algorithm or period transcendence result is claimed.

## 4. Actual divisor products on powers of a CM elliptic curve

Take X=E_d^g for 1<=g<=3. The same square lattice provides
complex multiplication by i on every factor. In the dual
Betti cycle basis x_j,y_j of H^1, pullback by multiplication
by i sends x_j to -y_j and y_j to x_j. The rational
derivation J on the exterior cohomology algebra is defined
by these actions on degree-one generators and the ordinary
degree-zero Leibniz rule. Over C its eigenvalues on H^{a,b}
are +/- i(a-b), with a fixed overall sign convention.
In degree 2p its kernel is precisely the rational Hodge
subspace of type (p,p). Construct the full rational matrix
and compute its kernel by exact elimination, without assuming
that it is spanned by algebraic classes.

The point class of E is x wedge y, for the positively
oriented real and imaginary period basis. Pull it back by
the algebraic homomorphisms

    projection onto factor j,
    (z_j,z_k) -> z_j+z_k,
    (z_j,z_k) -> z_j+i*z_k.

The resulting divisors have classes respectively

    x_j wedge y_j,
    (x_j+x_k) wedge (y_j+y_k),
    (x_j-y_k) wedge (y_j+x_k).

These are actual algebraic divisors, since addition and
complex multiplication are algebraic morphisms of the
elliptic curve over C. Products are algebraic cycle classes
in the Chow ring; their Betti classes multiply by the wedge
product. The checker generates a basis of their span in
each degree by multiplying the preceding basis by every
divisor, then selecting pivot columns. It separately checks
that the span lies in ker J and has the same dimension.
For any supplied rational Hodge class, solve its coordinates
in these explicit divisor products and replay the reconstruction.
Non-Hodge classes are rejected. The tests target g=3 with
Hodge dimensions 1,9,9,1 and a nontrivial CM divisor for g=2.

This is a bounded exact reconstruction in an already-known
family of powers of a CM elliptic curve. It does not assume
or prove general Hodge class realization. No arbitrary
abelian variety, arbitrary CM type, or general motivic
comparison is established.

## 5. Verification

Four engines, nine regression methods and five scoped Lean
contracts are integrated into pinned Lean 4.14.0 and Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84. Strict warnings
and sorryAx checks apply. Contracts check supporting rank,
period determinant and Chern arithmetic identities rather
than end-to-end formal refinement of comparison theorems.
Tests cover mixed Tate purity and strictness, rejected
filtration maps, negative line classes, nilpotence,
virtual classes, independent Riemann-Roch, Legendre
determinant, actual CM divisor reconstruction, non-Hodge
input and forged certificates. New verification is pending.

Seven-track TGA fingerprints are updated with zero canonical
promotions. General mixed Hodge structures, higher K-theory,
general de Rham comparison, arbitrary abelian varieties and
rational Hodge class realization remain outstanding. No
Millennium Prize solution is claimed.

Run:
    python -m unittest discover -s tests -p 'test_hodge_periods.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/HodgePeriods.lean
