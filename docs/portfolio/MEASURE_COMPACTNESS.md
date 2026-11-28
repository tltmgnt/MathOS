# Exact measure integration, weak convergence and compactness

This milestone extends the functional-analysis and PDE branches with
rational step-function integration, exact finite conditional
expectations, distributional jump measures, quantitative compactness
of weighted sequence balls, and explicit weak-convergence witnesses.

## Measure and integration

```python
from mathos.research import step_measure as m

f = {"partition":[0,"1/3",1],"values":[2,-1]}
assert m.integral(f) == 0
assert m.lp_power(f,2) == 2
c = m.conditional_expectation(f,[0,"1/2",1])
assert m.verify_projection(f,[0,"1/2",1],c)
d = m.dyadic_modulus(f,"1/100")
assert m.verify_dyadic_modulus(f,"1/100",d)
```

A step function is represented by a strictly increasing rational
partition of [0,1] and one rational value per half-open cell.
Endpoint values do not affect Lebesgue integrals. The exact
integral is the sum of cell lengths times values. Integer Lp
powers, inner products and distances are evaluated on the common
refinement. This is a special class of measurable functions,
not an implementation of arbitrary sigma algebras or measures.

Conditional expectation onto a finite partition is the mean on
each cell. The residual has zero cell integral; hence it is
orthogonal to every cellwise constant function. The certificate
checks the exact Pythagorean identity and squared projection
error. For dyadic partitions at level n, only cells crossing
a jump can have nonzero residual. Their total length is at
most J*2^(-n) where J counts actual jumps. If A is the total
oscillation, the squared error is bounded by J*A^2*2^(-n).
The modulus gives a level after which every dyadic projection
is strictly within epsilon in L2. It does not materialize
the exponentially large dyadic partition.

## Distributional derivative

```python
test = {"partition":[0,"1/2",1],"values":[0,1,0]}
c = m.distributional_derivative(f,test)
assert m.verify_derivative(f,test,c)
```

For an interior partition point x_j, the derivative measure
has an atom of mass f_right-f_left. The checker records these
atoms, their total variation, and the pairing with a continuous
piecewise-linear test vanishing at both endpoints. The equality
between this pairing and the negative integral of f times the
test derivative follows by integration by parts on every cell.
The jump formula also holds for smooth compactly supported
tests by the same mathematical argument, but the numerical
checker only evaluates the supplied piecewise-linear tests.
The atom measure is not claimed to be an L2 Sobolev derivative.

## Compactness of weighted sequence balls

```python
from mathos.research import weak_compactness as w

c = w.compactness(4,2,1)
assert w.verify_compactness(4,2,1,c)
v = {"prefix":[],"amplitude":"1/2","ratio":"1/2"}
location = w.locate(v,4,2,1,c)
assert w.verify_location(v,4,2,1,location)
```

Consider the entire ball of real infinite sequences with

    sum_(j>=0) (1+j)^s |x_j|^2 <= B,  s >= 1.

Every omitted coordinate j>=N has weight at least (1+N)^s.
The squared l2 tail is therefore at most B/(1+N)^s.
Choose N by doubling and bisection so that this bound is
strictly below epsilon^2/4. Round the first N coordinates
to the nearest grid point of spacing epsilon/(2*max(1,N)).
Every coordinate is bounded by sqrt(B), which is bounded
by an integer computed with exact integer square roots.
The finite grid covers those coordinates and the rounding
error is at most N*spacing^2/4. The resulting finite support
centers form an epsilon net for the entire weighted ball
in l2. The centers need not belong to the ball.

This proves total boundedness mathematically; the ball is
closed in l2 by coordinate convergence and nonnegativity of
finite partial weighted sums. Together with completeness of
l2, this gives compactness. The numerical certificate is a
quantitative tail and rounding witness, not a formal Lean
proof of that compactness theorem. The center iterator is lazy;
a caller can locate a represented geometric-tail vector
without enumerating the net. A huge dimension or grid can
still make materialization infeasible. No subsequence extraction
algorithm for arbitrary input sequences is implemented.

## Weak convergence and lower semicontinuity

```python
limit = {"prefix":[2],"amplitude":1,"ratio":"1/2"}
test = {"prefix":[-1,2],"amplitude":3,"ratio":"-1/2"}
c = w.weak_modulus(limit,2,0,test,"1/10000")
assert w.verify_weak_modulus(limit,2,0,test,"1/10000",c)
g = w.norm_limit(limit,2,0)
assert w.verify_norm_limit(limit,2,0,g)
```

The represented family is x_n = x + a*e_(n+offset), or
x_n = x + a/(n+1)*e_(n+offset). Every l2 test y has
coordinates tending to zero, so these bounded moving-mode
perturbations converge weakly to x. A constant nonzero
amplitude prevents strong convergence. The decaying
amplitude gives strong convergence. For a represented
geometric-tail test vector, the exact tail modulus bounds
every later coordinate, yielding a sufficient index for
the weak pairing error to be strictly below epsilon.
The exact squared norm limit is ||x||^2+a^2 for constant
amplitude, and ||x||^2 for decaying amplitude, since the
cross term vanishes. This exhibits the lower semicontinuity
gap for these particular families; it is not a general weak
convergence oracle.

## Assurance and scope

```sh
python -m unittest discover -s tests -p 'test_measure_compactness.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/MeasureCompactness.lean
```

Six regression tests cover integrals, projection, dyadic
convergence, distributional jumps, finite nets, weak/strong
distinction, norm gaps, malformed inputs and tampering.
Large symbolic cases include 150-decimal-place dyadic
tolerances and a net dimension exceeding 10^100 without
materializing the grid. Six separate Mathlib contracts cover
finite weighted tails, grid-radius estimates, cell energies,
orthogonal decomposition, jump algebra and norm gaps.

The numerical checkers use shared exact rational arithmetic.
They are not end-to-end Lean refinements. There are no fixed
application-level partition, index, precision, grid dimension
or weight-order ceilings; integer arithmetic and storage
remain finite. The initial scope is the unit interval with
Lebesgue measure and real weighted l2 sequence spaces.
General measure theory, nonlinear compactness, time-space
compactness, arbitrary weak solution extraction, Galerkin
convergence for nonlinear PDEs and the Millennium Prize
regularity and mass-gap problems remain outstanding.
