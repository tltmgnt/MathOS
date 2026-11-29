# Gauge fixing, flat SU(2) moduli and one-bubble limits

## Audit and scope

PRs #455, #456, #459 and #463 all passed their eleven workflows,
including pinned Mathlib runs 46228994645, 46229015312,
46229366369 and 46230083501 respectively. They are marked merged
into their respective bases; this does not establish that the whole
stack is on main. At audit main did not contain the new BPST engine.
This branch starts at the verified #463 head 039a06f7fb539afedc330dea5259dc40943c2a0a.
New verification is independent.

## 1. Global abelian Coulomb gauge on a flat torus

On R^n/(2*pi Z)^n with 2<=n<=4, represent a real connection
one-form on the trivial U(1) bundle by

    A=h+sum_k (c_k cos(k.x)+s_k sin(k.x)).

Combine repeated frequencies and replace negative representatives
with the canonical lexicographic sign, reversing sine coefficients
when needed. The convention for gauge action is A -> A-d chi
with U(1) gauge exp(i chi) (and its integer winding counterpart).
For each nonzero k set q=|k|^2, u=<k,c_k>/q, v=<k,s_k>/q.
Subtract the differential of -v cos(k.x)+u sin(k.x). The resulting
cosine and sine vectors c_k-u*k and s_k-v*k are perpendicular
to k and hence divergence-free. Integer winding subtracts m_j
from the harmonic coefficient, with m_j=floor(h_j+1/2), so that
the canonical harmonic coefficients belong to [-1/2,1/2).
This represents precisely the gauge orbit for these inputs:
any two co-closed representatives differing by a gauge differential
differ only by integer harmonic periods, because a periodic harmonic
real gauge potential is constant. The standard lift of a circle-valued
gauge to the universal cover gives the integer winding decomposition.
No arbitrary bundle trivialization or non-Abelian gauge is inferred.

The curvature wedge is unchanged. The exact Lagrange identity gives
|k wedge c|^2=|k|^2|c|^2-<k,c>^2, and similarly for s.
With normalized Haar integrals, Parseval therefore gives

    ||grad A_C||_2^2 = ||F||_2^2,
    ||A_C||_2^2 <= n/4+||F||_2^2,
    ||A_C||_(H1)^2 <= n/4+2||F||_2^2.

These are global estimates independent of the frequency support.
For two Coulomb representatives with squared curvature norms at
most M, their squared L2 difference on modes |k|>N is at most
4M/N^2, by the first identity and the squared triangle inequality.
The checker independently calculates the actual high-mode difference
and exact low-mode distance including the harmonic part. Bounded
low-dimensional mode coefficients admit subsequences; a diagonal
argument and the uniform tail estimate give relative L2 compactness
and weak H1 subsequences for the represented sequence class.
The half-open harmonic box can have a boundary limit, which can be
reduced modulo integers again if desired. The finite pair certificate
does not construct an infinite sequence or its weak limit, and it
does not extend the result to non-Abelian gauge compactness.

## 2. Flat SU(2) torus moduli and deformation complex

A flat torus representation is a tuple of commuting unit quaternions
q_i=(s_i,v_i) with s_i^2+|v_i|^2=1. The represented holonomies have
rational coordinates. Commutation is equivalent to v_i cross v_j=0,
so all imaginary vectors lie on a common line unless all are zero.
The classical flat-connection/holonomy correspondence identifies
flat gauge orbits with simultaneous conjugacy classes; this is a
mathematical dependency rather than a verified general reconstruction
of a connection.

Conjugation preserves scalar components and acts on imaginary
components by SO(3), with every proper rotation lifting to SU(2).
For commuting tuples the scalar components and Gram matrices are a
complete invariant. Indeed, if a nonzero vector a is matched to b,
equal Gram matrices force each remaining vector to be the same
multiple of a or b respectively. If a!=b, the reflection with normal
a-b takes a to b, and a second reflection with normal perpendicular
to b fixes b and corrects the determinant. The product is a rational
rotation witness, checked for orthogonality, determinant one and
action on every vector. The lift need not have rational quaternion
coordinates. The all-central case uses the identity rotation.

For q=(s,v), the adjoint action on the Lie algebra is

    R_q w=(s^2-|v|^2)w+2<v,w>v+2s(v cross w).

Its rational matrix is orthogonal. For commuting q_i the operators
T_i=R_qi-I commute. The standard torus cellular cochain complex
with this local system is the Koszul cochain complex with differential
sum e_i wedge T_i. The checker constructs every differential,
verifies d^2=0, and computes rational harmonic representatives and
cohomology using the existing exact elimination engine.

If all holonomies are central the whole adjoint space is fixed.
Otherwise the fixed space is their common axis; on the orthogonal
plane at least one T_i is invertible. Contraction by that index
composed with its inverse contracts the Koszul complex on the plane.
Consequently

    dim H^k = fixed_dimension * binom(n,k),

where fixed_dimension is three in the central case and one otherwise.
The checker verifies the formula against the explicit complex.
The scalar cellular Laplacian sum T_i^T T_i vanishes on the fixed axis
and on its orthogonal complement has eigenvalue 4 sum_i |v_i|^2.
This is checked directly as a matrix identity. It is not a continuum
spectral gap independent of holonomy; it tends to zero approaching
central holonomy.

Classically the torus SU(2) flat character variety is the maximal
torus to the n-th power modulo the simultaneous Weyl involution.
The cohomology H0 is the infinitesimal stabilizer, H1 gives
infinitesimal flat deformations modulo infinitesimal gauge, and H2
is an obstruction space. These dimensions are not assertions that
all infinitesimal deformations integrate, particularly at central
representations. This is not the moduli space of arbitrary instantons
or a general nonlinear Kuranishi construction.

## 3. BPST punctured gauge and one-bubble convergence

Let x=(x0,x1,x2,x3), u=|x|^2>0, d=u+rho^2. In the preceding
BPST normalization put q=x3+x0*i+x1*j+x2*k and g=q/sqrt(u).
Write B_i=sum eta_ij x_j for the regular symbols. The imaginary
parts of qbar*dq are B_i; those of dq*qbar are M_i, obtained by
negating the purely spatial eta_ij and keeping mixed symbols.
Thus Ad_g B_i=M_i. In the Lie basis e_a=imaginary_unit_a/2,
the regular connection is 2B_i/d and its transform by g^-1 is

    A_i^sing=Ad_g A_i^reg+g partial_i(g^-1)
            =-2rho^2 M_i/(u*d).

All these expressions are rational at rational punctured points.
The checker computes the adjoint rotation, verifies the gauge
transform, differentiates the singular connection independently,
and compares its curvature with Ad_g F^reg. It checks the invariant
curvature norm and divergence zero (Coulomb in flat coordinates).
Antisymmetry gives the Coulomb identity globally on the punctured
space. The gauge is not smooth at the omitted center.

For |x|>=delta>0, |M_i|<=|x| and each derivative of M_i has norm
at most one. Thus

    |A_i^sing| <= 2rho^2/delta^3,
    |partial_j A_i^sing| <= 10rho^2/delta^4,
    |F|^2 <= 96rho^4/delta^8.

The derivative estimate uses
u(2u+rho^2)<=2(u+rho^2)^2.
For a translated instanton centered at a and an intended limit
center b, outside B_R(b) the actual center distance is at least
delta=R-||a-b||_1, provided delta>0. Substitute this radius into
the bounds and use the exact radial energy fraction from the
previous milestone. The normalized energy measure satisfies

    W1(mu_(rho,a),delta_b) <= ||a-b||_1+2rho.

As rho->0 and a->b, the connections converge in the displayed
singular gauges to the flat connection in C1 on compact subsets
away from b, and the energy measures converge to a single atom of
mass 8*pi^2. The rescaling x=a+rho*y pulls the regular connection
back to the unit-scale BPST connection; coefficients of one-forms
scale by rho and those of two-forms by rho^2. The checker explicitly
replays both identities at the supplied profile point. The limiting
flat energy is zero and the defect equals the original BPST energy.

This is an explicit one-bubble degeneration with an actual punctured
gauge and rescaled profile, not a sum of independent fields claimed
to solve Yang-Mills, nor a general bubble-tree compactification.

## 4. Assurance and remaining gaps

Three engines, nine regression methods, six supporting Lean contracts
and seven-track TGA integration are included. Pinned Lean 4.14.0 /
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 replays the new
contracts with strict warnings and sorryAx rejection. The contracts
cover elementary projection, tail, reflection and radial arithmetic,
not the complete gauge theory or analytic compactness proofs.
Tests cover winding, exact orbit equivalence, high-mode budgets,
central/noncentral cohomology, invalid nonflat representations,
punctured gauge covariance, energy defect, rescaling and tampering.

General nonlinear Coulomb gauges, covariant Sobolev estimates for
arbitrary connections, Uhlenbeck compactness, epsilon regularity,
arbitrary instanton moduli, bubble trees and interacting quantum
Yang-Mills existence and mass gap remain unresolved implementation
obligations. No canonical claim is promoted and no Millennium Prize
solution is claimed.

Run:
    python -m unittest discover -s tests -p 'test_gauge_compactness.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/GaugeCompactness.lean
