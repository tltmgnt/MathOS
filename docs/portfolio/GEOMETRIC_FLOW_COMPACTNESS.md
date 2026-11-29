# Geometric flow, nonlinear dissipation and singularity benchmarks

## Audit

PR #450 passed all eleven workflows. PR #455 passed its Kähler
Python tests but failed strict Lean replay 46228275746 at the
Dolbeault symbol normalization, unnecessary sequence focus in the
Green estimate and Fubini-Study positivity proof. The repairs
are committed on its branch at 6e044e35df657bdba2b1aeaf49ae286084a39c8c
and merged into PR #456 at 21332851977cfd98d2da6a423869279e41f7e83f.
This branch descends from that merge. Repairs require fresh CI;
no successful replay is inferred from editing a proof.

## 1. One-variable compact torus Kähler-Ricci estimates

Use the Hermitian normalization from the previous Monge-Ampere
milestone, with Kähler coefficient a*u(x,t), a>0 constant,
and periodic real x of period 2*pi. The imaginary coordinate
is passive. The unnormalized Kähler-Ricci equation in this
normalization is

    u_t = D (log u)_xx, D=1/(4a).

Initial densities are 1+sum c_k cos(k*x), with nonzero integral
frequencies combined modulo sign. Put B=sum |c_k|<1 and
m=1-B, M=1+B. The following estimates hold for any smooth
positive solution on its interval of existence. We do not
infer existence from a finite certificate.

The equation in nondivergence form is
u_t=D*(u_xx/u-u_x^2/u^2). At a spatial extremum the gradient
vanishes and the second derivative has the required sign.
The parabolic maximum principle gives m<=u<=M, and periodic
integration preserves the normalized mean one. With normalized
Haar integrals and E=integral (u-1)^2, integration by parts gives

    E'=-2D integral u_x^2/u <= -(2D/M) E.

The last step is the mean-zero circle Poincare inequality
with first eigenvalue one. Gronwall gives
E(t)<=E(0) exp(-2Dt/M), and the accumulated integral of
u_x^2/u is at most E(0)/(2D). The exact initial Fourier
energy is sum c_k^2/2. Dyadic exponential intervals enclose
the decay factor outward.

To obtain spatial compactness rather than merely L2 decay,
put p=(log u)_x. Differentiation gives
p_t=(D/u)(p_xx-p*p_x). A second maximum-principle argument
bounds |p| by its initial maximum, itself at most
sum |k*c_k|/m. Hence |u_x| is bounded by L=M sum |k*c_k|/m.
Uniform boundedness and equicontinuity imply relative
compactness of the time slices in C0 by Arzela-Ascoli.
For 0<r<=1, averaging over the arc of radius r and applying
Cauchy-Schwarz gives

    |u(x)-1| <= L*r + sqrt(pi*E(t)/r)
             <= L*r + sqrt(4*E(t)/r).

The engine returns the smaller of this bound and B, using
outward square-root intervals. If a smooth solution exists
for all positive times, first choosing a small r and then
large t proves uniform convergence to the flat coefficient.
Uniform positive metric comparison also yields uniform
comparison of lengths and distances on the fixed torus.
These are spatial C0 compactness and conditional convergence,
not curvature compactness or a proof of long-time existence.

For two solutions u,v with mean one let w=u-v and define
H=integral w*(-partial_x^2)^(-1)w using the inverse on
mean-zero functions. The initial H is computed exactly as
sum (c_k-d_k)^2/(2 k^2). The self-adjoint inverse and
periodic integration give

    H'=-2D integral (u-v)(log u-log v)
       <= -(2D/M*) integral (u-v)^2,

where M* bounds both densities from above. The log mean
value inequality proves this since its derivative is at
least 1/M*. H is nonincreasing and the time integral of
the L2 squared difference is bounded by H(0)*M*/(2D).
In particular smooth solutions with equal initial data
are equal. This is a stability estimate, not an extension
to unspecified weak solutions.

## 2. Exact conservative rational cycle flow

On an n-vertex cycle with positive states u_j, take symmetric
edge mobility b_j=2/(u_j+u_(j+1)). The signed flux
b_j*(u_(j+1)-u_j) is a rational approximation to the
logarithm difference. Use explicit conservative evolution

    u_j^+=u_j+hD*(flux_j-flux_(j-1)).

Under 4hD<=m=min initial u, each update is a convex
combination of its own and neighboring states, so extrema
contract and positivity is preserved. Flux cancellation
preserves the sum exactly. Freeze the mobilities at the
current state: the update matrix is I-hD*L_b, where L_b
is a symmetric weighted graph Laplacian. Its spectrum
lies in [0,4/m], by the inequality
sum b_j*(v_j-v_(j+1))^2<=4/m sum v_j^2. Thus the update
matrix is positive semidefinite and has eigenvalues <=1.
For variance E=mean squared deviation from the preserved
mean, this implies

    E^+ <= E - hD/M * mean_j (u_j-u_(j+1))^2.

The unweighted cycle gap is 4 sin^2(pi/n)>=16/n^2 for n>=3,
using concavity of sine on [0,pi/2]. Consequently

    E^+ <= (1-16hD/(M*n^2)) E.

The checker computes every rational update and verifies the
maximum principle, exact conservation and both inequalities.
The cap of eight steps limits rational denominator growth.
This is a discrete nonlinear dissipative system, not a
validated solver of the continuum Ricci equation; no spatial
or temporal discretization error is certified.

## 3. Explicit ancient Rosenau sphere flow

For t<0 write s=-t and use cylindrical coordinates x in R,
theta modulo 4*pi. The classical Rosenau metric is

    g=u(dx^2+dtheta^2),
    u=sinh(s)/(cosh(x)+cosh(s)).

At either end use r=exp(-|x|/2), phi=theta/2 with period
2*pi. Then the metric is
8*sinh(s)/(1+2*cosh(s)*r^2+r^4) times
(dr^2+r^2*dphi^2). This is smooth and positive at r=0,
so both ends cap smoothly, giving a sphere. Put S=sinh(s),
C=cosh(s), X=cosh(x), Y=sinh(x). With t=-s,

    u_t=-(1+C*X)/(X+C)^2=(log u)_xx.

The identities C^2-S^2=1 and X^2-Y^2=1 prove the exact
Ricci flow equation g_t=-2 Ric(g), since the Gaussian
curvature of the conformal metric is

    K=(1+C*X)/(2*S*(X+C)).

The code independently encloses both differential
expressions; overlap is a consistency check, not the proof
of equality. For all x,

    1/(2*S) <= K <= C/(2*S),

because X,C>=1. The area is 8*pi*s by the substitution
tanh(x/2) in the integral of u over the cylinder.
This flow becomes extinct at t=0. Under parabolic scaling
by 1/s, the conformal factor approaches 1/(1+cosh x),
the smooth round metric with curvature 1/2. The ratio
to that metric is bounded uniformly by

    2*S/(s*(1+C)) <= (u/s)*(1+X) <= S/s.

Both bounds approach one as s tends to zero, including
the caps. Similarly s*K lies between s/(2*S) and
s*C/(2*S), both tending to 1/2. Thus the singularity is
Type I in this explicit solution, and there is a quantitative
C0 relative metric and curvature limit. No general
Cheeger-Gromov convergence theorem is asserted.
In the ancient direction s tends to infinity, the conformal
factor approaches one locally in x since
1-u=(X+exp(-s))/(X+C). The curvature tends to zero for
fixed x by the formula, though the cap curvature does not
tend to zero. Interval arithmetic provides pointwise
enclosures and global rescaled bounds at supported rational
s and x. The numerical cap is s in [1/1000,16], |x|<=16;
the analytic identities and limits hold outside the cap.

## 4. Assurance

Three engines, nine new regression methods and six elementary
Lean contracts are integrated into pinned Lean 4.14.0 /
Mathlib 4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84.
Strict warning and sorryAx rejection remain enabled.
The tests target energy decay and equicontinuity, H^-1
stability, CFL rejection, rational dissipation, explicit
ancient flow PDE and curvature intervals, round and local
cylinder limits, and forged certificates. Lean proves
supporting algebraic identities, not the complete
parabolic maximum principle, compactness or Ricci flow theory.

Seven-track TGA source fingerprints and relevance are updated.
General Kähler-Ricci and three-dimensional Ricci flow existence,
surgery, nonlinear curvature compactness, singularity
classification and end-to-end formal refinement remain open
implementation obligations. No Millennium Prize solution is claimed.

Run:
    python -m unittest discover -s tests -p 'test_geometric_flow_compactness.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/GeometricFlowCompactness.lean
