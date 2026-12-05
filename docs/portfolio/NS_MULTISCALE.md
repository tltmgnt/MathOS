# Parabolic multiscale analysis and periodic discrete recurrence

This milestone checks exact rescaling of full Fourier-time residuals,
energy balances and critical tails, transports certified continuation
chains, and excludes specified amplified recurrences on the fixed
periodic domain. It is not a nonexistence theorem for arbitrary
self-similar singularities on Euclidean space.

## Exact parabolic transformation

For a positive integer d, define

    v_d(t,x) = d v(d^2 t,d x).

The map x -> d x is a covering of the same period-2*pi torus.
It preserves normalized spatial integration, rather than shrinking
the integration domain by a factor d^3. A coefficient at frequency
k and time degree j is mapped to frequency d*k with coefficient
d^(1+2*j) times its original value. Reality and divergence freedom
are preserved. The new time horizon is T/d^2; viscosity is unchanged.

The full projected differential residual transforms as

    r_d(t,x) = d^3 r(d^2 t,d x).

The implementation recomputes the full nonlinear convolution and
differential terms on both sides and checks coefficient equality.
The Leray symbol is invariant under multiplication of a nonzero
frequency by d. The inverse transform is available only for a
field whose frequencies belong to the lattice d Z^3.

```python
from mathos.research import navier_stokes_multiscale as m
from mathos.research import navier_stokes_continuum as local
u = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/10000",0],[0,0]]}
     for k in (-1,1)]
v = local.taylor(u,1,2)
c = m.certify(v,1,"1/16",8,[7,8,16])
assert m.verify(v,1,"1/16",8,[7,8,16],c)
original = m.inverse_rescale(m.rescale(v,8),8)
```

## Energy and scale-localized flux

Kinetic energy scales by d^2; integrated viscous dissipation,
nonlinear transfer and residual work also scale by d^2 (the
integrands scale by d^4 and time is compressed by d^2).
The checker replays both cascade certificates, checking all total
and cutoff energy balance terms and the signed integrated flux.
A scaled cube cutoff N corresponds to the original cutoff floor(N/d).
The homogeneous critical X_-1 polynomial tail bound is unchanged
at these paired cutoffs; the total X_-1 majorant is unchanged too.
Cutoffs are supplied sparsely and no full frequency cube is allocated.
The identities concern the represented approximations, including
their residuals, not an assumption of exact PDE evolution.

## Transport of robust continuation

For the order-zero Wiener norm, the covering transform multiplies
the norm and uncertainty by d. In the robust slab construction of
NS_CONTINUATION.md, transform the horizon T to T/d^2, the radius
R to d R, and the smoothing bound H to H/d. The inequality
H^2 nu >= 36 T remains unchanged in relative terms. The approximate
norm V and the robust defect D multiply by d. Consequently
q=2 H (V+R) is invariant and the invariant-ball inequality scales
by d. Both the radius and D/(1-q) error bounds multiply by d.
This argument is not asserted for the earlier inhomogeneous
higher-order norms, whose weights do not transform by a single
common factor.

```python
from mathos.research import navier_stokes_continuation as cont
steps = [{"approximation":v,"horizon":"1/16",
          "radius":"1/1000","smoothing":"3/2"}]
chain = cont.chain(u,1,0,steps)
w = m.rescale_chain(u,1,steps,chain,8)
assert m.verify_rescaled_chain(u,1,steps,chain,8,w)
```

The rescaled chain is replayed from the transformed initial data;
the verifier checks the covered horizon, outgoing error, each
inspected slab status, its contraction factor and robust defect.
A failed slab remains failed and the uninspected suffix is not
transported. This creates no evidence beyond the successful prefix.

## Exclusion of a particular discrete amplified recurrence

Consider two times t1<t2 of an unforced periodic solution. An
integer-covering recurrence with d>1 would require

    u(t2,x) = d u(t1,d x).

On the fixed torus the L2 norm of the right side is d times
the earlier L2 norm. The unforced energy inequality says that
the later norm is no larger than the earlier norm. Reverse
triangle therefore gives

    ||u(t2)-d u(t1,d x)||_2 >= (d-1)||u(t1)||_2.

For order >=1 the certified mild path has bounded spatial
derivatives and the standard periodic energy inequality applies
(e.g. test the projected evolution by finite Fourier projections,
then use convergence of the velocity and its first derivatives).
The numerical checker does not formalize this PDE energy argument.
It verifies a caller-supplied rational lower bound L>0 on the
earlier exact norm by requiring (L+e1)^2 <= the squared nominal
norm, where e1 is the replayed Wiener error. L=0 is always safe.
The resulting energy gap (d-1)L excludes the recurrence when
strictly positive.

Independently, the exact squared mismatch D between the two
nominal profiles is computed, including modes outside either
profile's support. If D>(e2+d e1)^2, triangle inequality alone
excludes exact recurrence, without using the energy law.
Both methods refer to endpoints within the successful prefix.
If neither gives a strict exclusion, the result is inconclusive.

```python
chain = cont.chain(u,1,1,steps)
w = m.recurrence_gap(u,1,1,steps,chain,0,1,2,"1/10000")
assert w["status"] == "recurrence_excluded"
assert m.verify_recurrence_gap(u,1,1,steps,chain,0,1,2,"1/10000",w)
```

This is a discrete self-similarity diagnostic for a very specific
fixed-domain recurrence, not a general backward self-similar
blowup exclusion. Local Euclidean zooms have different energy
scaling; e.g. for a localized R^3 field the squared L2 norm
of d u(d x) scales by d^-1, not d^2. No claim is made for
continuous spatial scaling on a fixed torus, arbitrary shrinking
neighborhoods, asymptotically self-similar profiles, or solutions
beyond the verified interval.

## Verification

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_multiscale.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSMultiscale.lean
```

Five tests cover nonzero flux covariance, non-dyadic covering factors,
dilation by 2^120, degree-12 time polynomials, a cutoff of 10^80,
inverse lattice validation, successful and failed slab transport,
positive recurrence gaps, zero profiles and tampering. Five scoped
Mathlib contracts check critical-weight cancellation, integrated
flux scaling, contraction scaling, scalar energy-gap comparison
and lower-norm arithmetic. CI confirmation is required. No fixed
application-level frequency, covering factor, degree or cutoff cap
is imposed; exact coefficient growth, decimal conversion and
finite machine resources remain constraints. The mathematical
dependencies and Python checks are not end-to-end kernel refinements.
General localized self-similar profile equations, nonlinear
concentration compactness and arbitrary-data singularity exclusion
remain outstanding.
