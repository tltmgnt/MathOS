# Spectral energy cascade and dynamic critical-tail barriers

Extends the periodic unforced 3D Navier–Stokes research engines with exact
time-integrated spectral energy transfer, uncertainty-aware flux bounds and
a conditional dynamic criterion for critical-tail suppression.

## Signed shell transfers

Use the same solenoidal, conjugate-symmetric Gaussian rational Fourier-time
polynomials as GALERKIN_CONTINUUM.md. Write v for an approximation, r for its
full projected differential residual, and P_j for the orthogonal projection
onto the dyadic shell 2^j <= |k|_infinity < 2^(j+1). The mean mode has label
-1. The time-integrated transfer mediated by shell p from donor q to
receiver k is

    T[p,q,k] = - integral <P_k v, (P_p v dot grad) P_q v> dt.

The pairing is normalized real spatial L2, and all signed Fourier modes
are included. The receiving field is solenoidal, so the Leray projection
does not affect this pairing. Periodic integration by parts and
divergence freedom of the mediator imply T[p,q,k]=-T[p,k,q].
The implementation checks this antisymmetry exactly. The product of
time monomials is integrated as T^(degree+1)/(degree+1). Sparse transfer
entries whose signed total vanishes are omitted.

For a cube cutoff N, Q_N retains the modes outside the cube.
Positive flux means energy input to Q_N from its complement. Same-band
donor and receiver exchanges cancel. The code checks the reverse exchange
and the exact low, high, shell and total energy balances, with residual work:

    E(T)-E(0)+nu integral ||grad v||^2
        = integrated nonlinear input + integral <v,r>.

Each projected balance uses the corresponding projected quantities.
The residual is computed from the full convolution, not a Galerkin-truncated
nonlinear term. Modes absent in the approximation cannot receive energy
in its instantaneous pairing, but can still contribute to its residual.
These identities are for the approximation, not evidence that it solves
the exact PDE.

```python
from mathos.research import navier_stokes_cascade as c
u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
w = c.certify(u,1,1,[0,1,10**80])
assert c.verify(u,1,1,[0,1,10**80],w)
```

## Flux of a certified continuum path

For a replayed robust continuation prefix of Wiener order s>=1,
the exact path u and its polynomial v on each slab have norms bounded
by U, and the path difference is bounded by e (the checked outgoing
error is also a uniform path bound). Define the instantaneous flux

    F_N(w) = - <Q_N w, (w dot grad)w>.

The trilinear expression is bounded by the product of three
order-one Wiener norms: the derivative multiplier is bounded by the
order-one weight, and the Fourier pairing is bounded by the product
of coefficient l1 norms. The cutoff is a norm contraction.
Telescoping one factor at a time bounds

    |F_N(u)-F_N(v)| <= 3 U^2 e.

Thus each slab of duration T contributes at most 3*T*U^2*e to the
error in its integrated flux. continuation_flux adds these errors and
the exact polynomial fluxes on the successful prefix. It records an
interval for each cutoff and reports forward or inverse net transfer
only when the entire interval is strictly positive or negative.
Otherwise direction is undetermined, including exact zero flux.
It does not extrapolate past a failed slab or certify an instantaneous
flux sign from a time-integrated sign.

## Dynamic high-tail suppression

Work with the homogeneous critical norms of NS_CRITICAL.md and a
smooth mean-zero solution. At cube cutoff N let a_H=X_-1(high),
b_H=X_1(high), z_H=X_0(high), z_L=X_0(low).
The high-output critical equation and the divergence-form bound give

    a_H' + (nu/3)*b_H <= F + 6*z_L*z_H + 3*z_H^2,

where F bounds the X_-1 norm of the high-output low-low nonlinearity.
This is not the signed energy flux; it is an absolute critical forcing
majorant. Suppose z_L^2<=L2 uniformly and choose 0<eta<nu/9.
While a_H<=eta, Cauchy-Schwarz z_H^2<=a_H*b_H and Young's inequality
with delta=nu/3-3*eta>0 give

    6*z_L*z_H <= (delta/2)*b_H + (18*L2/delta)*a_H.

Since b_H >= (N+1)^2*a_H, it follows that

    a_H' <= F-gamma*a_H,
    gamma = delta*(N+1)^2/2 - 18*L2/delta.

If a_H(0)<eta, gamma>=0 and F<=gamma*eta, scalar comparison
prevents the first contact with eta at any finite time. This works
also at equality F=gamma*eta, because the initial inequality is strict.
Alternatively, on a specified finite duration T, while below the barrier
a_H'<=F+max(0,-gamma)*eta. The strict inequality

    a_H(0)+T*(F+max(0,-gamma)*eta)<eta

prevents first contact throughout that interval.

The default squared low-norm majorant is 6*((2N+1)^3-1)*||u(0)||_2^2,
from the unforced energy law and Cauchy-Schwarz over six real components
per signed frequency. The default F=3*L2 follows from the critical
bilinear estimate. A caller may supply tighter bounds; the certificate
explicitly labels each tighter bound as an unverified uniform-in-time
hypothesis. No instantaneous spectral diagnostic is accepted as evidence
of a future bound. With no tighter assumptions, the scalar inequalities
are sufficient along a smooth solution by the standard energy law;
the high-tail continuation argument in NS_CONCENTRATION.md then applies
on the specified horizon (or at every finite horizon for an invariant
barrier). This is a conservative sufficient criterion, not a necessary
condition for regularity or a new global regularity proof.

```python
from mathos.research import navier_stokes_tail_barrier as b
small = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/1000",0],[0,0]]}
         for k in (-1,1)]
w = b.barrier(small,1,0,"1/18")
assert b.verify(small,1,0,"1/18",w)
assert w["invariant_barrier"]
```

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_cascade.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSCascade.lean
```

Six tests cover nonzero triad exchange, exact polynomial integration,
arbitrary cube cutoffs, residual work, certified-prefix flux uncertainty,
strict barrier conditions and explicit unverified hypotheses, malformed
inputs and tampering. Five separate Mathlib contracts cover scalar
transfer cancellation, trilinear telescoping, Young absorption,
frequency damping and inward comparison. They do not formalize the
full PDE, Fourier energy identity, scalar ODE barrier theorem or
continuation argument end to end. CI must confirm execution.
There is no fixed frequency, polynomial degree or cutoff ceiling;
the exact convolution and rational arithmetic may be expensive.
The scope remains unforced periodic mean-zero data for the barrier
criterion and periodic solenoidal Fourier-time candidates for flux
diagnostics. Arbitrary-data uniform tail control, dynamical cascade
exclusion, nonlinear profile decomposition and full formal refinement
remain outstanding. No Millennium Prize solution is claimed.
