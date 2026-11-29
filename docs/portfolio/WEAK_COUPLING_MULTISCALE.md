# Exponential Wilson weights, weak coupling and multiscale comparison

## Audit and scope

This milestone extends PR #469 at 1dd899e5a1283d848ba0222ad6c7c0d10f5ce520.
At initial audit all nine new Python character-network regression
methods passed in pinned run 46271260672; two workflows, including
the final Lean replay, were still running. No completed prerequisite
failure was found. This branch preserves the previous truncated
character-action engine but introduces the full exponential weight.
The new verification is independent.

## 1. Full single-plaquette SU(2) exponential action

Let q be a unit quaternion, x=q0=tr(q)/2, and Haar probability
on SU(2). Its x marginal has density (2/pi) sqrt(1-x^2) on [-1,1].
For beta>0 the Wilson density is

    w_beta(q)=exp(beta*x)/Z_beta.

The classical modified Bessel series is

    I_n(beta)=(beta/2)^n/n! * S_n,
    S_n=sum_(k>=0) (beta^2/4)^k/(k! (n+1)...(n+k)).

In Weyl angle coordinates x=cos theta, the fundamental characters
are U_j(x)=sin((j+1)theta)/sin(theta), with label j equal to twice
the spin and dimension j+1. Integration against the Haar angle
density (2/pi) sin^2(theta), followed by the Bessel recurrence
I_j-I_(j+2)=2(j+1)I_(j+1)/beta, gives

    Z_beta=2 I_1(beta)/beta=S_1,
    lambda_j=I_(j+1)(beta)/I_1(beta).

Here lambda_j is the convolution multiplier on the dimension
(j+1)^2 matrix-coefficient sector; the character coefficient of
the normalized density is (j+1) lambda_j. This is the actual
exponential Wilson single-plaquette weight, not the previous
positive finite-character action.

The series is positive. After retaining k=0,...,M-1, the first
omitted term is computed exactly, and all subsequent ratios
are at most beta^2/[4(M+1)(n+M+1)]. If this is not strictly
below one the requested enclosure is rejected. The first omitted
term divided by one minus this ratio bounds the remaining series.
All endpoints are rational and the multiplier quotient is rounded
outward. The bounds are intersected with [0,1] by character
orthogonality and the bound on normalized characters. Caps:
beta<=256, labels<=512, terms<=1024, precision 24..128 bits.
The Bessel/Weyl identities are classical dependencies.

## 2. Fixed-representation weak-coupling expansion

Under the Wilson law let y=beta*(1-x). Its law is the Gamma(3/2,1)
probability measure reweighted by

    w(y)=sqrt(max(0,1-y/(2 beta))).

This follows by substitution in the Haar marginal. The gamma
moments are E y=3/2 and E y^2=15/4. For all y>=0,
0<=1-w(y)<=y/(2 beta), hence the normalization is at least
D=1-3/(4 beta). For beta>3/4,

    |E_W y-3/2| <= 3/(beta D),
    E_W y^2 <= 15/(4D).

Indeed, the numerator of the mean difference is bounded by
E[y(1-w)]+(3/2)E[1-w]<=3/beta. Let f_j=U_j/(j+1).
Then f_j(1)=1, f_j'(1)=j(j+2)/3 and |f_j|<=1 on [-1,1].
The classical Markov polynomial derivative inequality applied
twice gives sup |f_j''|<=j^4. Taylor expansion with remainder yields

    lambda_j=1-2 C_j/beta+epsilon_j,
    C_j=j(j+2)/4,
    |epsilon_j| <= [j(j+2)+15 j^4/8]/(beta^2 D).

The heat kernel in the existing Casimir convention has multiplier
exp(-t C_j), so at t=2/beta the additional first-order exponential
remainder is bounded by 2 C_j^2/beta^2. The engine compares the
independent Bessel and heat intervals with this uniform-in-x
fixed-label analytic bound. This establishes the leading
weak-coupling behavior at each fixed representation, not an
estimate uniform over unbounded representation labels.

## 3. Independent convolution blocks and multiscale error

For n independent central Wilson increments at fixed beta,
the convolution multiplier is lambda_j^n. The heat comparison
has time t=2n/beta. At each fixed j, the preceding O(beta^-2)
single-step estimate and telescoping powers in [0,1] give
O(n/beta^2) error, hence fixed-sector convergence when
beta tends to infinity and n/beta tends to a fixed positive value.

For a finite uniform density bound retain j<N. Since |chi_j|<=j+1,
each retained multiplier error contributes at most (j+1)^2
times its interval error. Use S_(j+1)<=S_1 to bound lambda_j by
(beta/2)^j/(j+1)!. The tail majorant for (j+1)^2 lambda_j^n
has successive ratios for j>=N bounded by

    ((N+2)/(N+1))^2 * (beta/(2(N+2)))^n.

For the heat tail use the majorant ratio

    ((N+2)/(N+1))^2 / (1+t(2N+3)/4).

If both ratios are below one, the geometric bounds on the two
tails plus the retained error give a sup norm density estimate,
and half that estimate bounds TV distance under Haar probability.
Otherwise the routine reports a missing tail certificate and
uses the trivial TV bound one. These estimates can be conservative;
no uniform TV convergence theorem is inferred from the finite
retained cutoffs.

The multiscale routine composes up to sixteen independent blocks,
each with its own beta and count. The reference heat times add.
Convolution is TV-contractive, so the sum of individual block
errors bounds the total error. A second direct product of retained
sector intervals and a tail bound from any one block provide
an independent estimate; the minimum is returned.
This is a controlled semigroup comparison of independent central
increments, not an interacting four-dimensional spatial RG map.
No closure of the Wilson action under general blocking is claimed.

## 4. Coupled finite four-dimensional full Wilson measure

For an actual open cubical box use the shifted partition

    Z_shift=E_product_Haar exp(-beta sum_p (1-Re tr(U_p)/2)).

This includes every exponential plaquette interaction, without
a character truncation. The weight lies between exp(-2 beta P)
and one, where P is the number of faces. Jensen gives the lower
bound exp(-beta P) since each individual face has Haar holonomy
in the reference measure.

Tree gauge leaves E-V+1 independent Haar quaternions, setting
the spanning-tree edges to identity. For a chord variable in a
cap |q-1|<=delta, 0<delta<=1, the Haar probability is at least
delta^3/16: integrate the x marginal on
[1-delta^2/2,1-delta^2/4], where sqrt(1-x^2)>=delta/2 and
2/pi>=1/2. If all chord variables belong to the cap then by
the triangle inequality and unitary multiplication the product
around each face has distance at most 4 delta from identity.
For a unit quaternion, 1-x=|q-1|^2/2, so each face defect
is at most min(2,8 delta^2). Thus a second lower bound is

    (delta^3/16)^(E-V+1) exp(-beta P min(2,8 delta^2)).

The larger of the two lower bounds is used. A greedy edge-disjoint
face set gives an upper bound: their reference holonomies are
independent Haar, and every omitted shifted plaquette factor
is at most one. If the set has k faces, the upper bound is
(exp(-beta) Z_beta)^k. Reciprocal enclosures of positive
exponentials avoid premature underflow of the lower bound.

For total defect H=sum_p (1-x_p), the Wilson probability of
H>=h is at most exp(-beta h)/Z_shift. The lower bound above
makes this explicit. On a fixed finite graph one can take
delta proportional to beta^(-1/2); then the lower bound decreases
only polynomially in beta (with exponent depending on the graph),
so this proves concentration at zero total defect for each fixed
box. The constants deteriorate with volume. No continuum
tightness or spatial refinement uniformity follows. The interval
may be very wide even within the finite numerical caps.

## 5. Conditional two-loop ultraviolet running

For pure SU(N) use x=g^2/(16*pi^2) and s=log(mu/mu0).
The classical perturbative coefficients in this convention are
B=22N/3 and C=68N^2/3. Supply, as a hypothesis, a remainder
coefficient K>=0 on a positive solution of

    dx/ds=-B x^2-C x^3+r(s), |r(s)|<=K x^4.

The implementation does not derive these coefficients or the
remainder from a lattice action. Let y=1/x. The differential
inequalities become

    B+C/y-K/y^2 <= y' <= B+C/y+K/y^2.

If F=B-K x0^2>0, y is increasing and y'>=F. Given y in [l,h]
at the start of a nonnegative step dt, monotonicity gives

    h_new=h+dt*(B+C/l+K/l^2),
    l_new=l+dt*max(F,B+C/h_new-K/l^2).

These follow by bounding the entire step with y>=l and
y<=h_new. The endpoints are rounded outward on a fixed dyadic
grid, with the independently proved lower bound y>=1/x0+F*s
also retained. Inversion gives the coupling interval at every
step. The resulting sufficient logarithmic scale for x<=epsilon
is max(0,(1/epsilon-1/x0)/F). It is conditional on the supplied
remainder hypothesis and solution existence throughout the
interval, not a theorem of nonperturbative asymptotic freedom.

## 6. Assurance and remaining obligations

Three engines, nine regression methods and six supporting Lean
contracts are integrated into pinned Lean 4.14.0 / Mathlib
4bbdccd9c5f862bf90ff12f0a9e2c8be032b9a84 with strict warning and
sorryAx rejection. Lean checks elementary Casimir, gamma weight,
cap, drift, reciprocal and telescoping identities, not the
entire analytic/representation theory. Tests cover Bessel
recurrence, fixed-sector asymptotics, missing tail bounds,
multiscale comparison, actual four-dimensional full action,
conditional running, invalid inputs and forged certificates.
All seven TGA research tracks retain zero canonical promotions.

Interacting spatial renormalization with controlled generated
effective interactions, uniform volume/refinement estimates,
nonperturbative beta function, continuum Schwinger distributions,
relativistic OS reconstruction, and a finite positive physical
Yang-Mills mass gap remain outstanding. No Millennium Prize
proof is claimed.

Run:
    python -m unittest discover -s tests -p 'test_weak_coupling_multiscale.py' -v

In the pinned Mathlib checkout:
    lake env lean -DwarningAsError=true /path/to/MathOS/formal/WeakCouplingMultiscale.lean
