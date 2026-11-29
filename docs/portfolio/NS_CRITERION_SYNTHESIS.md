# Counterexample-guided critical criterion synthesis

This milestone replaces a conservative constant in the periodic
critical-space argument with a universally certified sharper constant.
It searches and refutes rational inequality candidates, not fluid
solutions, and distinguishes obstruction of this specific template
from obstruction of general regularity.

## Universal Leray column estimate

For a nonzero frequency k, the Leray matrix is I-kk^T/|k|_2^2.
Its induced component-l1 norm is the largest absolute column sum;
the same norm bounds the action on separate real and imaginary parts.
For the first column write x=|k_1|, y=|k_2|, z=|k_3|.
The column sum is

    (y^2+z^2+x(y+z))/(x^2+y^2+z^2).

The other columns follow by permutation. A proposed positive
rational bound C is universal if 2C(C-1)>=1, by the identity

    4C [C(x^2+y^2+z^2)-(y^2+z^2+x(y+z))]
      = (2Cx-y-z)^2
        + 2(2C(C-1)-1)(y^2+z^2) + (y-z)^2.

Every term is nonnegative when the scalar margin is nonnegative.
This is a universal proof by squares, not finite frequency testing.
Conversely if C>0 fails the scalar test, the direction (1,C,C)
violates the proposed column inequality: the difference of right
and left numerators is C(2C(C-1)-1)<0. For rational C the integer
mode (denominator(C), numerator(C), numerator(C)) represents this
direction exactly. The first coordinate basis vector attains the
column sum. For C=0 use k=(0,1,0). The checker records the actual
column norm and strict rational violation. This basis vector is
not required to be solenoidal: the estimate being refuted is a
bound on the Leray operator on its input space.

The sharp universal column constant is therefore

    C_* = (1+sqrt(3))/2.

Its irrationality prevents equality with a rational candidate.
The lazy refine() generator starts with [1,3/2] and bisects
using the exact universal test. Each lower endpoint has an
explicit integer counterexample; each upper endpoint has the
sum-of-squares certificate. There is no prescribed precision
ceiling.

For diffusion the identity
3(x^2+y^2+z^2)-(x+y+z)^2=(x-y)^2+(y-z)^2+(z-x)^2
proves the sharp inequality |k|_2^2 >= d |k|_1^2 for d<=1/3.
The mode (1,1,1) refutes d>1/3.

## Sharper critical criterion

With the homogeneous norms of NS_CRITICAL.md, let a=X_-1,
z=X_0 and b=X_1. The full divergence-form convolution satisfies
the bound C*z^2 in X_-1: the divergence coefficient is bounded
by |k|_1 times the input component masses, which cancels the
inverse output weight. Apply the universal column estimate
to the result. As before, z^2<=a*b. Therefore for every symmetric
Galerkin truncation,

    a' + nu*d*b <= C*z^2 <= C*a*b.

Let M=X_-1(u0). If delta=nu*d-C*M>0, the barrier and integration
argument of NS_CRITICAL.md gives

    a(t)<=M, integral b<=M/delta, integral z^2<=M^2/delta.

The prior conservative higher-order constants 3*2^(s+1) and
diffusion 1/3 remain valid independently of the newly selected
C and d. Thus the existing higher-order Gronwall bounds and
documented smooth continuum limit argument apply to finite
mean-zero Fourier initial data. The new criterion records each
higher-order exponent symbolically and lists the dependencies
separately. Only the universal scalar algebra is covered by the
new Lean contracts; the Galerkin and continuum implications
are documented mathematical arguments, not a complete kernel
refinement.

The original critical threshold nu/9 is sufficient but
conservative. Choosing C=3/2 and d=1/3 gives the larger strict
threshold 2nu/9. Optimizing within this separable template gives
the limiting threshold nu/(3 C_*), approximately 0.244nu.
This does not imply that data outside the template are irregular.

## Exact synthesis and obstruction

For M>0, the strict absorption condition with the optimal
diffusion constant requires C < nu/(3M). The target is rational.
If the universal symbol test at the target fails, it supplies
an integer witness and proves that no valid constant strictly
below the target can succeed in this template. Otherwise the
target is strictly above C_*; exact bisection produces a rational
upper bound strictly below the target in finitely many steps.
For zero initial data the first universal upper bound suffices.
There is no fixed candidate count or numeric precision limit.
The certificate includes the trace and the selected criterion,
or the template obstruction and an unresolved obligation.

```python
from mathos.research import navier_stokes_criterion_synthesis as c
u = [{"k":[k,0,0],"j":0,"u":[[0,0],["1/10",0],[0,0]]}
     for k in (-1,1)]
w = c.synthesize(u,1,[0,1,2])
assert c.verify_synthesis(u,1,[0,1,2],w)
assert w["status"] == "sufficient_criterion_found"
```

This example has M=1/5, exceeding the old nu/9 threshold
at viscosity one; the new margin is 1/30.
The adaptive strategy engine tries the synthesized route if
its original initial critical route fails. The new evidence
uses version v2; legacy v1 strategy certificates retain
replay with the original route selection. SQLite checkpoints
retain their configuration and prefix representation. New
results are reassessed against the stronger route.

## Verification boundary

```sh
python -m unittest discover -s tests -p 'test_navier_stokes_criterion_synthesis.py' -v
# In the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/NSCriterionSynthesis.lean
```

Six regression cases cover exact counterexamples, signed and
large frequencies, 301 lazy brackets, strict margins, dilation,
high-order symbolic bounds, strategy integration, malformed
inputs and tampering. Five scoped Lean contracts cover the
universal square identity, its inequality, the obstruction
direction, sharp diffusion and critical absorption. CI must
confirm execution. The algebra is specific to this chosen
template, not automatic discovery of all possible PDE criteria.
General large-data regularity, general Euclidean data and
end-to-end formal refinement remain outstanding. Finite
arithmetic resources remain. No Millennium Prize solution is
claimed.
