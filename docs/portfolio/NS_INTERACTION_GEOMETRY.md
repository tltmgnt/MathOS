# Nonlinear interaction geometry and invariant spectral spans

This milestone uses the exact structure of the periodic incompressible
nonlinearity instead of relying only on norm smallness. It distinguishes
instantaneous cancellation, cancellation throughout the heat orbit,
and closure of a finite real Fourier subspace.

## Polarized interactions

For a real solenoidal Fourier polynomial u, define B(u,v) to be the
Leray projection of (u dot grad)v. Each unordered pair of input
frequencies contributes its two ordered interactions (one for a
diagonal pair). The code compares this projected contribution to
the negative projection of the corresponding cross products with
curl u. This is the polarization of

    P((u dot grad)u) = -P(u cross curl u),

because the omitted gradient is grad(|u|^2/2). The certificate retains
every pair, including pairs whose output lies outside the original
support, and verifies their sum against the full convolution.
A zero sum is an instantaneous identity only.

## Helical decomposition

On a nonzero solenoidal mode k, the Fourier curl operator
C_k(v)=i k cross v is self-adjoint for the complex Euclidean inner
product, and C_k^2=|k|^2 I. Write d=|k|^2, e=|u_k|^2 and
h=Re <u_k,C_k u_k>. Then

    E_plus  = (e+h/sqrt(d))/2,
    E_minus = (e-h/sqrt(d))/2.

These are squared coefficient lengths in the positive and negative
helical subspaces, not kinetic energies with a factor 1/2. The code
checks |C_k u_k|^2=d e and h^2<=d e^2 exactly. If d is a square
integer, it constructs the exact rational eigencomponents
(u_k +/- C_k u_k/sqrt(d))/2, checking orthogonality and energy
reconstruction. Otherwise it encloses h/sqrt(d) using rational
root intervals at a caller-selected precision. The zero mode is
recorded separately. Pure polarization is detected by equality
in the squared helicity bound. Equal curl eigenvalues cancel
the polarized rotational interaction, including interactions
between different directions on the same shell.

## Exact heat orbit, not just instantaneous cancellation

Split the initial data into the finitely many occupied Laplacian
shells u_a, indexed by a=|k|^2. The proposed heat orbit is

    u(t) = sum_a exp(-nu*a*t) u_a.

Its projected nonlinearity is a sum of exponentials with rates
nu*(a+b). Grouping all polarized shell-pair contributions by the
integer a+b gives exact coefficient fields F_d with

    B(u(t),u(t)) = sum_d exp(-nu*d*t) F_d.

Distinct real exponential rates are linearly independent: order
them increasingly, divide by the slowest exponential and let
t tend to infinity, then repeat. Thus the full heat orbit solves
the unforced periodic projected equation if and only if all
F_d vanish. The pressure is recovered by the usual periodic
Poisson reconstruction. The certificate retains every group
and an explicit nonzero witness if the ansatz fails. No temporal
sampling, Fourier truncation or smallness threshold is involved.
Failure excludes only this heat ansatz.

In particular, any finite real Beltrami field with a common
curl eigenvalue is a global exact heat solution at arbitrary
amplitude, even for full-rank three-dimensional frequency support.

```python
from mathos.research import navier_stokes_interactions as g

u=[]
for k,v in [((1,0,0),[(0,0),(1,0),(0,1)]),
            ((0,1,0),[(0,1),(0,0),(1,0)]),
            ((0,0,1),[(1,0),(0,1),(0,0)])]:
    for sign in (-1,1):
        u.append({"k":[sign*x for x in k],"j":0,
                  "u":[[a,sign*b] for a,b in v]})
c=g.heat_orbit(u,1)
assert g.verify_heat(u,1,c)
assert c["status"]=="global_exact_heat"
```

The global gradient integral is bounded by the sum over nonzero
modes of the component complex-l1 mass times |k|_1/(nu |k|^2).
This bound is valid for the exact heat orbit and does not include
the gradient-free mean mode.

The tests also include an example with a zero initial nonlinear
sum but a nonzero heat-orbit nonlinearity. A planar stream function
psi=2 cos x+2 cos y has horizontal velocity (psi_y,-psi_x);
the passive vertical component psi^2 minus its mean is initially
constant along its streamlines. The passive component contains
two different diffusion rates, however, so heat evolution destroys
that cancellation. The groups with squared-rate sums 3 and 5
are individually nonzero and cancel only at time zero.

## Finite invariant nonlinear ODEs

A candidate real spectral subspace is given by a finite list of
linearly independent real solenoidal Fourier fields b_i. It need
not be a coordinate subspace, a single shell, or a space with
zero nonlinearity. Exact sparse rational elimination checks

    u_0 in span(b_i),
    nu Delta b_i in span(b_i),
    -B(b_i,b_i) in span(b_i),
    -B(b_i,b_j)-B(b_j,b_i) in span(b_i) for i<j.

These conditions are sufficient for closure of the complete
polynomial RHS for every real coefficient vector, by polarization.
All output modes are retained before elimination. Each check
contains exact original-basis coordinates and a reconstructed
residual outside the span, if nonzero. Independent basis vectors
are checked by nonzero pivot elimination. The certificate also
computes the exact real L2 Gram matrix of the basis, which is
positive definite by independence and Parseval.

For a closed subspace, write u(t)=sum_i c_i(t)b_i. The checked
linear and quadratic coefficients define a finite polynomial ODE.
It has a locally unique solution. The full PDE energy identity
gives nonincreasing squared L2 norm because transport cancels
and viscosity is positive. The positive definite Gram matrix
therefore bounds the coefficient vector on every finite horizon;
a finite-dimensional polynomial ODE cannot cease to exist while
its coefficients stay bounded. The solution is globally smooth
in space and time and satisfies the full periodic projected PDE.
This is a documented analytic argument, not a complete Lean
ODE/PDE refinement. No approximate integration is used to
establish invariance. The test example of a constant mean
advecting a sine/cosine shear has nonzero quadratic coupling
and a three-dimensional invariant span.

The automatic shell-span proposal takes one basis field per
occupied initial shell. closure_search lazily augments this span
by a checked independent residual whenever a closure condition
fails. Each iteration strictly enlarges the span and returns a
standalone replayable certificate. There is no fixed dimension
or iteration ceiling. If the generated invariant span is infinite,
the search need not terminate. The finite results do not assert
a singularity or finite-dimensional closure of arbitrary data.

```python
from itertools import islice
for result in islice(g.closure_search(u,1),10):
    basis=[g._unpack_field(f) for f in result["basis"]]
    assert g.verify_subspace(basis,u,1,result)
```

The caller's islice budget merely pauses consumption. The search
generator itself is not a persistent queue; a yielded basis is
portable for independent replay. The opt-in assess_strategy wrapper
uses the previous directional assessment first, then checks exact
heat and initial shell-span routes if unresolved. It does not
automatically run unbounded closure expansion or change legacy
checkpoint behavior.

## Assurance

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_interactions.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSInteractionGeometry.lean
```

Six regression cases cover arbitrary-amplitude full-rank Beltrami
cancellation, the initial-versus-heat counterexample, rational
helical energy intervals, nonzero invariant ODE coupling, lazy
closure expansion, sparse frequencies 10^80 and tampering.
Six scoped Lean algebra contracts cover polarization, equal-eigenvalue
cancellation, scalar helical energy, heat-rate multiplication,
pivot normalization and energy comparison. They do not prove
the entire Fourier rotational identity, spectral decomposition,
exponential independence or global ODE argument end to end.
New CI must confirm execution. No fixed application-level frequency,
amplitude, span dimension or precision cap is introduced. Exact
convolution and elimination still consume finite resources.
General infinite invariant spaces, near-invariant stability and
arbitrary-data global regularity remain outstanding. No Millennium
Prize solution is claimed.
