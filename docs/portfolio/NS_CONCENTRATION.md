# Critical frequency concentration and conditional singularity exclusion

This milestone integrates the scale-critical implementation from #400
on the updated #398 continuation branch and adds sparse shell analysis,
critical tail cutoffs, a high-low frequency absorption criterion, and
replayable high-tail bounds for certified continuation prefixes.
It does not certify a finite-time singularity or resolve arbitrary-data
regularity.

## Exact frequency concentration diagnostics

```python
from mathos.research import navier_stokes_concentration as c

u = [{"k":[k,0,0],"j":0,"u":[[0,0],[1,0],[0,0]]}
     for k in (-1,1)]
s = c.shells(u)
assert c.verify_shells(u,s)
w = c.tail_cutoff(u,"1/100")
assert c.verify_tail_cutoff(u,"1/100",w)
```

For the real, mean-zero, solenoidal Fourier representation of
NS_CRITICAL.md, write X_m for the homogeneous norm with frequency
weight |k|_1^m and component complex l1 mass. The dyadic shell
j contains frequencies 2^j <= |k|_infinity < 2^(j+1).
The exact certificate records critical mass X_-1, velocity
mass X_0, dissipation mass X_1 and normalized squared L2 energy
on each occupied shell. Shells partition the nonzero support.
The cutoff routine sorts only occupied frequencies and finds
the least nonnegative integer cube cutoff N whose omitted
critical mass is strictly below the requested tolerance.
It does not allocate a full frequency cube. This is an
instantaneous diagnostic; a concentrated initial field alone
is not evidence of dynamic cascade or singularity.

## Conditional high-frequency regularity estimate

```python
w = c.conditional(u,1,1,"1/36",1,2,[0,1,20])
assert c.verify_conditional(u,1,1,"1/36",1,2,[0,1,20],w)
assert w["premise"] == "uniform_high_critical_tail_unverified"
```

Let u be a smooth unforced mean-zero incompressible periodic
3D Navier-Stokes solution on a finite time interval, with
viscosity nu>0. Set a=X_-1, z=X_0 and b=X_1. Split the
velocity norm into z_L and z_H at the cube |k|_infinity<=N;
define a_H and b_H on the high modes. The critical estimate
of NS_CRITICAL.md gives

    a' + (nu/3)*b <= 3*z^2.

For any theta>0,

    z^2 <= (1+1/theta)*z_L^2 + (1+theta)*z_H^2,
    z_H^2 <= a_H*b_H.

The crucial additional hypothesis is a_H(t)<=eta for the
entire interval. It is not inferred from the initial field.
With C=(2N+1)^3-1 nonzero low frequencies and E=||u(0)||_2^2,
Cauchy-Schwarz over the six real component coordinates
per mode and the unforced energy law imply

    z_L^2 <= 6*C*E.

Thus with delta=nu/3-3*(1+theta)*eta>0 and
F=18*(1+1/theta)*C*E,

    a' + delta*b <= F.

Integrating over any duration t<=T gives

    a(t) + delta*integral_0^t b <= M+F*T = A,
    integral_0^t z^2 <= A^2/delta,

where M=X_-1(u(0)). The last inequality uses z^2<=a*b.
The higher-order Fourier estimates of NS_CRITICAL.md then
bound X_m by its initial value times exp(G_m), with
G_m=3*(3*2^(m+1))^2*A^2/(2*nu*delta). These are finite
symbolic rational exponents, not materialized exponentials.
The low-frequency initial amplitude may be arbitrarily large;
the high-tail hypothesis is essential.

For a smooth solution approaching a finite maximal time T*,
a strict uniform high-tail bound on a fixed cube would give
bounded high-order norms up to T*. The standard local
smooth-solution continuation argument then excludes blowup
at T*. Equivalently, if a smooth solution does blow up at
finite T*, then for every fixed cube cutoff N,

    limsup_(t -> T* from below) X_-1((1-P_N)u(t)) >= nu/9.

Indeed, if the limsup were smaller, choose eta strictly
between it and nu/9 and choose theta>0 sufficiently small.
On the final interval the uniform high-tail hypothesis holds;
start the argument at a smooth time inside that interval.
The earlier compact time interval causes no singularity.
This necessary concentration condition is a mathematical
consequence of the documented estimates, not a proved
concentration-compactness profile decomposition, nor a
kernel-checked continuation theorem. The arithmetic
certificate explicitly labels the hypothesis unverified.
If delta<=0 it reports inconclusive.

## Replay actual finite-interval evidence

```python
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_continuum as local

small = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]}
         for k in (-1,1)]
plan = [{"approximation":local.taylor(small,1,2),
         "horizon":"1/16","radius":"1/1000","smoothing":"3/2"}]
chain = cont.chain(small,1,2,plan)
r = c.continuation_tail(small,1,2,plan,chain,1,1,[0,2])
assert c.verify_continuation_tail(small,1,2,plan,chain,1,1,[0,2],r)
```

For every successful robust slab, the nominal high critical tail
is bounded by summing absolute coefficients times T^j/|k|_1.
If the path uncertainty is at most e in the inhomogeneous
Wiener order s, its high critical tail is bounded by

    e / ((N+1)*(N+2)^s).

This follows because |k|_1>=N+1 on all omitted modes. The
maximum of the initial tail and all successful slab bounds
is a uniform bound for the certified mild path on its
covered interval. Failed slabs add no coverage. The output
also supplies the corresponding conditional smooth-solution
estimate but does not independently establish smoothness,
the future high-tail hypothesis, or continuation beyond the
verified endpoint. The standalone conditional theorem and
replayed mild-path evidence remain distinct.

## Verification and limitations

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_critical.py' -v
python -m unittest discover -s tests -p 'test_navier_stokes_concentration.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSCritical.lean
lake env lean /path/to/MathOS/formal/NSConcentration.lean
```

The new tests cover sparse shell level 120, strict tail
cutoffs, large low-frequency amplitudes under explicit
conditional hypotheses, failed slab prefixes, propagated
uncertainty, tampering, order 1000 and a symbolic cutoff
of 10^80. Four new scoped Mathlib contracts cover square
splitting, absorption, integrated dissipation and weight
conversion. They do not formalize the Fourier energy law,
full continuum estimates or smooth continuation theorem.
CI must confirm execution. No fixed frequency, order or
cutoff ceiling is imposed by this module; exact integer
and rational arithmetic still consumes finite resources.

General nonlinear profile decomposition, compactness of
rescaled solutions, proof of uniform high-tail smallness
for arbitrary data, dynamic cascade exclusion and complete
Lean refinement remain outstanding. No Millennium Prize
solution is claimed.
