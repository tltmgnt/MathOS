# Certified nonlinear analysis and periodic PDE approximation

This milestone connects the functional analysis infrastructure to a
specific nonlinear evolution equation and a coercive variational
problem. It provides exact rational certificates, with explicitly
stated analytic dependencies, rather than claiming a general PDE
solver or Navier-Stokes regularity theorem.

## Local semilinear heat solutions

Consider the real even periodic scalar equation on the circle of
period 2*pi:

    u_t = nu u_xx + u^2,   nu > 0.

Fourier coefficients are rational and symmetric in the signed
frequency k. A finite approximation v has polynomial time
coefficients. The full residual is

    r = v_t - nu v_xx - v^2.

The product is a full Fourier convolution in space and polynomial
convolution in time. Modes outside the approximation support are
retained, including the zero mode. No nonlinear truncation error
is silently dropped.

```python
from mathos.research import nonlinear_heat as heat
initial = [{"k":0,"coefficients":[1]}]
v = heat.taylor(initial,1,2)
c = heat.certify(initial,v,1,"1/8","1/16")
assert c["status"] == "local_mild_solution"
assert heat.verify(initial,v,1,"1/8","1/16",0,c)
```

The Taylor generator obtains the coefficient of t^(n+1) by
dividing the coefficient of t^n of nu*v_xx+v^2 by n+1.
It includes every generated mode. A Taylor polynomial is only
a candidate until its full residual and smallness conditions replay.

### Infinite-dimensional fixed-point argument

For a nonnegative integer s define

    ||a||_s = sum_(k in Z) (1+|k|)^s |a_k|.

The weights are submultiplicative, so this complete weighted
l1 space is a convolution Banach algebra. The heat semigroup
S(t) multiplies the kth Fourier coordinate by exp(-nu*k^2*t).
It is contractive and strongly continuous on this space. Work
in the complete space of continuous paths on [0,T] with the
supremum weighted norm, restricted to the closed real even
subspace. The mild solution map is

    Phi(u)(t) = S(t)u0 + integral_0^t S(t-a) u(a)^2 da.

The exact rational sum of absolute time coefficients weighted
by T^j gives upper bounds V for v and E for r on this entire
interval. I is the exact weighted norm of the initial mismatch.
Duhamel's identity for the finite smooth polynomial v yields
||Phi(v)-v|| <= I+T*E = D. For ||u-v|| <= R,

    ||Phi(u)-v|| <= D+T*(2V+R)*R,

and for two paths in the same ball,

    ||Phi(u)-Phi(w)|| <= 2T*(V+R)*||u-w||.

A certificate requires the first upper bound <= R and the
second factor strictly below one. Banach's fixed-point theorem
then gives a unique mild solution in that ball, with uniform
weighted error at most R. The existence result concerns the
entire infinite Fourier coefficient space, not just retained
modes. It is local in time and conditional on replayed smallness
bounds. Failed conditions are inconclusive, not blowup evidence.
No uniqueness outside the certified ball is asserted here.

The weak_residual helper evaluates an exact time-integrated
normalized spatial L2 pairing of r with a supplied real even
finite Fourier/time-polynomial test. It does not certify all
weak test functions or include initial and endpoint boundary
terms. The initial data argument is validated separately.

## Coercive elliptic variational problem

```python
from mathos.research import elliptic_variational as elliptic
f = [{"k":-1,"coefficients":[3]},
     {"k":0,"coefficients":[2]},
     {"k":1,"coefficients":[3]}]
c = elliptic.certify(f,[],1,2)
assert c["status"] == "unique_variational_minimizer"
assert elliptic.verify(f,[],1,2,c)
```

For -nu*u_xx+mu*u=f with nu,mu>0, the real even finite Fourier
forcing and approximation are constant in time. Each mode has
positive eigenvalue lam_k=mu+nu*k^2 and the exact solution is
u_k=f_k/lam_k. The certificate records the residual f_k-lam_k*v_k,
exact L2 and derivative errors, and the quadratic energy error

    E = sum_k |f_k-lam_k*v_k|^2 / lam_k.

For the normalized real H1 variational functional
J(v)=1/2 sum_k lam_k |v_k|^2 - sum_k f_k v_k,
the functional gap J(v)-J(u)=E/2. Since
lam_k >= min(mu,nu)*(1+k^2), the squared H1 error is at most
E/min(mu,nu). The solution is the unique global minimizer on
real periodic H1 (not merely in the represented approximation
space), by strict positivity and the Fourier expansion.
The finite support makes the solution and residual sums exact;
general rough forcing and nonlinear elliptic problems are not
implemented.

## Verification boundary

The numerical certificates use canonical hexadecimal rational
pairs and exact arithmetic; input coefficients use integers or
rational strings (or Python Fraction objects), not packed pairs.
The checker recomputes the relevant bounds and binds every input.
An inconclusive certificate can replay accurately without proving
existence. The Lean file formal/NonlinearPDE.lean contains five
scoped contracts for weight submultiplicativity, the scalar
difference of squares, invariant balls, quadratic variational
gaps and coercivity. The weighted convolution algebra, heat
semigroup, Duhamel identity, Banach theorem application and
Fourier variational argument are mathematical dependencies of
the numerical certificates, not end-to-end Lean refinements.

```sh
python -m unittest discover -s tests -p 'test_nonlinear_pde.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NonlinearPDE.lean
```

Regression cases cover constant solutions, off-support residual
modes, weighted norms, initial mismatch, inconclusive bounds,
a degree-70 Taylor polynomial, frequency 10^8, tampering and
elliptic energy/coercivity identities. No fixed application-level
frequency, polynomial degree or weight-order ceiling is imposed.
Full convolution and exact rational arithmetic can be expensive.
The shared producer/checker arithmetic is not formally refined.
Nonlinear vector PDEs, weak compactness, general Sobolev estimates,
global existence, Navier-Stokes regularity and the continuum
Yang-Mills mass gap remain outstanding. No Millennium Prize
solution or new mathematical theorem is claimed.
