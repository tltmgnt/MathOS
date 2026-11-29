# Classical gauge flow, BPST instantons and geometric concentration

## Scope and prerequisites

This branch extends draft PR #459, which contains the repairs to
PR #455 through PR #456. At initial audit the three repaired/new
pinned workflows were still pending. This is a classical gauge
theory milestone, not a construction of quantum Yang-Mills theory.

## 1. Homogeneous SU(2) gradient flow

Use the basis e_a=-i sigma_a/2 of su(2), with [e_a,e_b]=epsilon_abc e_c
and inner product -2 tr, so the bracket is the ordinary vector
cross product and the basis is orthonormal. A spatially constant
connection on a flat torus has curvature F_ij=A_i cross A_j.
Energy per unit volume is E=1/2 sum_(i<j) |F_ij|^2.
Its gradient in A_i is

    G_i=sum_j (|A_j|^2 A_i - <A_i,A_j> A_j).

The gradient flow A_i'=-G_i is the actual Yang-Mills flow in this
invariant homogeneous sector. The checker independently differentiates
the curvature using the product rule and verifies E'=-sum |G_i|^2.
Jacobi gives the homogeneous Bianchi identity. Homogeneity of the
quartic energy gives sum <A_i,G_i>=4E; a stationary homogeneous
connection must therefore have zero curvature. These identities
also hold after a simultaneous constant adjoint rotation of all A_i.

For three spatial directions A_i=q e_i, the ODE becomes q'=-2q^3,
with q(t)=q(0)/sqrt(1+4q(0)^2 t). The checker evaluates the square
of q exactly and encloses q by rational square-root bounds. Energy
is 3q^4/2 and its derivative is -12q^6. The solution converges to
the flat connection, but this is not a result for arbitrary data.

The covariant Laplacian on constant adjoint scalars is
L_A v=-sum_i [A_i,[A_i,v]]. The checker independently verifies
<v,L_A v>=sum_i |[A_i,v]|^2. This concerns the constant sector, not
a uniform spectral gap on arbitrary bundles or an interacting theory.

## 2. BPST instanton on Euclidean four-space

Choose the orientation dx0 wedge dx1 wedge dx2 wedge dx3 and the
self-dual 't Hooft symbols eta_ij in R^3, with eta_ij=e_i cross e_j
for 0<=i,j<=2 and eta_i3=e_i. Put rho>0, r^2=|x|^2, d=r^2+rho^2,
and B_i=sum_j eta_ij x_j. In regular gauge the connection is

    A_i=2 B_i/d.

Differentiating exactly gives partial_i A_j=2 eta_ji/d-4 x_i B_j/d^2.
The global homogeneous quadratic identity

    B_i cross B_j = r^2 eta_ij + x_i B_j - x_j B_i

is verified by polarization: values on each coordinate basis vector
and each sum of two distinct basis vectors determine all ten
coefficients of a homogeneous quadratic in four variables. This
is an exact finite polynomial identity test, not numerical
sampling of a general function. Substitution gives globally

    F_ij=-4 rho^2 eta_ij/d^2.

Self-duality is checked for each symbol with the oriented real
Hodge star. At every requested rational point the engine also
computes the connection, differentiates it, constructs curvature,
and independently computes the covariant derivatives of curvature
using the verified formula. It checks both the cyclic Bianchi
identity and sum_i D_i F_ij=0. Smoothness follows because d>0;
self-duality together with the ordinary Bianchi identity also
proves the classical Yang-Mills equation globally.
The squared curvature norm in the stated convention is
96 rho^4/d^4, giving energy density 48 rho^4/d^4.

## 3. Topological energy and radial concentration

For any Lie-valued two-form in oriented Euclidean four-space,
let F_+=(F+*F)/2 and F_-=(F-*F)/2. Orthogonality gives

    |F|^2=|F_+|^2+|F_-|^2,
    <F,*F>=|F_+|^2-|F_-|^2.

Therefore E_density=|F|^2/2 is bounded below by
|<F,*F>|/2. The pointwise excess is min(|F_+|^2,|F_-|^2).
Integrating gives E >= |integral <F,*F>/2|. For connections
with appropriate global topology and boundary behavior the
signed instanton charge convention used here is
k=-integral tr(F wedge F)/(8*pi^2). This is positive for the
self-dual BPST solution. No arbitrary curvature array implies
a global integral characteristic number.

For BPST use the radial Euclidean volume element 2*pi^2 r^3 dr.
The substitution z=r^2/(r^2+rho^2) changes the normalized
energy measure into the probability density 6z(1-z) dz.
Its integral is one; thus E=8*pi^2 and k=1 in the stated
convention. For a centered ball of radius R,

    z_R=R^2/(R^2+rho^2),
    mass_inside=z_R^2(3-2z_R),
    mass_outside=(1-z_R)^2(1+2z_R).

The second radial moment of the normalized measure is
integral r^2 dmu=2rho^2, by integrating
6rho^2 z^2 dz. Thus W1(mu,delta_0)<=sqrt(2)rho<=2rho.
For bounded Lipschitz tests with |f|<=1 and Lipschitz constant L,
the error in testing against delta_0 is bounded by
min(2Lrho, LR+2 mass_outside, 2). As rho tends to zero, the
energy measure converges to a single atom of mass 8*pi^2.
The curvature peak simultaneously grows like rho^(-4) in
squared norm. This is an explicit scale concentration sequence
of actual stationary classical solutions, not a proof of
bubbling for arbitrary sequences.

For 0<=R<=rho, z_R>=R^2/(2rho^2), so
R^4 sup_(B_R)|F|^2 <= 384 mass_inside.
This is a scale-invariant centered-ball curvature estimate
for the explicit family. It is not general epsilon regularity,
a Coulomb gauge theorem, or Uhlenbeck compactness.

## 4. Verification and remaining gaps

Three engines, nine regression methods, six supporting Lean
contracts, and a seven-track TGA fingerprint update are included.
The pinned Lean/Mathlib workflow runs the new Python suite and
strict Lean replay with sorryAx rejection. Lean contracts are
elementary real/rational energy and radial identities; they do
not provide an end-to-end formalization of gauge geometry.

The analytic dependencies are classical differential calculus,
the SU(2) Lie algebra identification, the Bianchi identity and
radial integration. The implemented examples are classical;
no general gauge flow existence, gauge fixing or compactness,
small-energy regularity, energy quantization for arbitrary
bubbles, continuum quantum construction, or mass gap is proved.
Canonical claim promotions remain zero across all seven tracks.

Run:
    python -m unittest discover -s tests -p 'test_gauge_flow_instanton.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/GaugeFlowInstanton.lean
