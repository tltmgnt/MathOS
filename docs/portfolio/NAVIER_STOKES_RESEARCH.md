# Navier–Stokes: exact Fourier–Galerkin research

The next specialized Millennium research milestone after #370 implements
three-dimensional real, incompressible periodic vector fields with exact
Gaussian rational Fourier coefficients. The model is the unforced equation
on the torus of period 2 pi in each coordinate. Viscosity is nonnegative
(including Euler at viscosity zero). The finite symmetric Galerkin mode
set is selected by the caller.

## Usage

```python
from mathos.research.navier_stokes_engine import certify, verify
from mathos.research.analytic_intervals import unpack

modes = [[1,0,0],[-1,0,0]]
velocity = [{"k":k,"u":[[0,0],[1,0],[0,0]]} for k in modes]
certificate = certify(modes, velocity, "1/3", orders=[0,1,2,8])
assert verify(modes, velocity, "1/3", certificate)
assert unpack(certificate["energy"]) == 1
print(unpack(certificate["energy_rate"]))  # -2/3
```

Each complex coefficient is an exact pair of integers, rational strings
or Fractions. Floats are rejected. Certificates serialize rational
numerators and denominators as canonical hexadecimal strings. Frequencies
are integer triples with no predetermined frequency, mode-count or
integer Sobolev-order ceiling. Zero coefficients can be omitted.

## Mathematical contract

Using normalized torus volume, write

    u(x) = sum_k u_k exp(i k·x),  u_-k = conjugate(u_k),  k·u_k = 0.

The full transport convolution is

    B_k = i sum_{p+q=k} (q·u_p) u_q.

For nonzero k, the Leray projection is P_k v = v - k(k·v)/|k|²;
P_0 is the identity. The pressure coefficient is i(k·B_k)/|k|²,
with zero mean. The projected full instantaneous velocity derivative is

    F_k = -nu |k|² u_k - P_k B_k.

The Galerkin derivative retains only modes in the supplied symmetric set.
The implementation computes the entire finite convolution, not an aliased
FFT or only in-set products. Discarded projected derivatives are reported
explicitly. Reality, incompressibility, zero transport energy and unchanged
mean follow from the input constraints and exact algebra.

The normalized energy and dissipation are

    E = (1/2) sum_k |u_k|²
    D = sum_k |k|² |u_k|²
    dE/dt = Re sum_k conjugate(u_k)·F_k = -nu D.

To see transport cancellation, pair the terms with p+q+r=0 and swap q
and r. The symmetric product u_q·u_r is unchanged and
(q+r)·u_p = -p·u_p = 0. Projection does not affect the energy pairing
because k·u_k=0, and restriction to the Galerkin set does not affect the
pairing since u has support in that set. These identities are checked
exactly on the provided field. For mean-zero fields, |k|²>=1 on every
nonzero mode gives D>=2E. Thus a differentiable trajectory of the
unforced Galerkin ODE satisfies E'<=-2nu E when mean-zero. This conditional
estimate does not certify a numerical trajectory or a PDE limit.

The engine also computes inhomogeneous integer-order Sobolev norm squares
sum_k (1+|k|²)^s |u_k|², and an upper bound on the sum of absolute
pointwise first derivatives using the Fourier coefficient l1 norm.

## Distinguishing finite and full equations

- stationary_full_pde: the complete projected derivative vanishes.
  The supplied trigonometric polynomial with its reconstructed
  pressure, held constant in time, is an exact stationary periodic
  solution of the stated unforced equations (including Euler).
- instantaneous_full_rhs_retained: the derivative is supported in the
  current Galerkin set at this state only. This does not guarantee
  invariance or exact future evolution.
- galerkin_only: the discarded projected derivative is nonzero.
  A stationary truncated state can therefore fail to be a stationary
  solution of the full equation.

Pressure is reconstructed on all convolution modes, even outside the
Galerkin set. Finite exact spatial calculation is not a verified
time-integration scheme.

## Formal verification and scope

formal/FourierNavierStokes.lean contains five real algebra contracts:
orthogonality of the pressure correction, divergence of the projection,
local transport triad cancellation, modal Poincare inequality and
conditional energy-rate nonpositivity. These use pinned Lean/Mathlib
and print their axioms. They are not formal proofs of the complete
Fourier calculus, Galerkin ODE existence, uniform regularity, or
convergence of Galerkin solutions. The Python certificate checker
recomputes the exact result with shared arithmetic, not a fully
independently refined proof kernel.

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_engine.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/FourierNavierStokes.lean
```

Tests exercise rational shear decay rates, pressure-balanced steady Euler
fields, nonzero leakage from apparently stationary truncations, seeded
divergence-free fields, frequency 10^6, Sobolev order 100, and tamper
controls. CI must confirm execution.

The full convolution costs quadratic work in nonzero coefficient count,
and dense spectral spaces grow rapidly. Large rational arithmetic
and memory remain practical constraints. No fixed-size model is
extrapolated to an infinite-domain claim. The periodic model here is
unforced and does not implement the full Clay problem statement,
the whole-space setting, arbitrary forcing, verified time evolution,
uniform high-norm estimates, or global regularity and uniqueness.
No Millennium Prize solution is claimed.
