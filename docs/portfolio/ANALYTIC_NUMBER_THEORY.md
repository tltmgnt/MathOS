# Riemann hypothesis: rigorous analytic number theory research

This is the next specialized research engine after the Boolean circuit
milestone (#369). It introduces exact rational complex point enclosures
of zeta and eta, analytic remainder bounds, lazy precision refinement,
finite prime-counting certificates and pinned Mathlib theorem contracts.

## Usage

```python
from mathos.research.riemann_engine import (
    enclose_zeta, verify_zeta, refine_zeta, prime_count, verify_prime_count,
)

c = enclose_zeta("1/2", "0", terms=32, bits=48)
assert verify_zeta("1/2", 0, c)
print(c["status"])

d = enclose_zeta(2, "3/2", terms=64, bits=48, method="dirichlet")
assert verify_zeta(2, "3/2", d)
p = prime_count(1000)
assert p["count"] == 168 and verify_prime_count(1000, p)
```

Input coordinates must be exact integers, rational strings or Fractions.
The default eta method accepts Re(s)>0. The Dirichlet route accepts
Re(s)>1. Eta counts pairs, Dirichlet counts individual terms.
Certificates carry exact hexadecimal numerator/denominator pairs for
coordinates, bounds and rectangle endpoints; these are not decimal
floating-point approximations. Precision and term counts are caller
selected. The lazy refinement iterator increases both without a fixed
iteration ceiling; callers decide when to stop.

## Analytic enclosure construction

Write s = sigma + it. For a positive integer n, evaluate n^(-s)
using exp(-sigma log n) times cos(-t log n)+i sin(-t log n).
All arithmetic rounds outward to dyadic rational endpoints.

* Logarithms use binary range reduction and the positive series
  log x = 2 sum_{j>=0} z^(2j+1)/(2j+1), z=(x-1)/(x+1), 1<=x<=2.
  After k terms the tail is bounded by 2 z^(2k+1)/((2k+1)(1-z²)).
* Exponentials use Taylor expansion on [0,1], a positive geometric
  remainder bound, inversion for negative arguments and repeated squaring.
* Sine and cosine use alternating Taylor bounds on [-1,1], followed
  by angle doubling. For a non-point argument, the 1-Lipschitz
  bounds widen the result by the argument interval radius.

The absolutely convergent Dirichlet series tail after N terms, for
sigma>1, has modulus at most N^(1-sigma)/(sigma-1).

The paired eta series sums (2k-1)^(-s)-(2k)^(-s) for k>=1.
For sigma>0, each difference is the integral of s*x^(-s-1)
on [2k-1,2k]. The omitted intervals after N pairs are disjoint and
contained in [2N+1,infinity). By the triangle inequality the tail
modulus is at most |s|*(2N+1)^(-sigma)/sigma; the engine uses the
rational upper bound |s|<=sigma+|t|. Uniform convergence on compact
subsets of sigma>0 and the identity theorem extend the absolutely
convergent identity eta(s)=(1-2^(1-s))*zeta(s) to that half-plane,
away from exceptional points of the quotient.

Each component of the partial sum is widened by the upper bound on the
tail modulus (imaginary part is exactly zero for real s). Complex
division uses a rectangle enclosure of the squared denominator norm
and refuses to divide if its lower bound is nonpositive. The eta
method returns denominator_unresolved at s=1 and whenever its
denominator cannot be excluded from zero. It does not attempt removable
singularities. A rectangle excluding the origin certifies nonvanishing
at the specific rational point under these analytic estimates; otherwise
the result is inconclusive, not a zero certificate. A point result
cannot certify a whole region or count zeros.

## Formal contracts

formal/AnalyticNumberTheory.lean replays existing exact Mathlib theorems
at the pinned v4.14.0 release: the Dirichlet series identity, nonvanishing
in Re(s)>1, trivial zeros and completed-zeta symmetry. It also binds the
exact Mathlib RiemannHypothesis proposition, without asserting a proof
of it. These are existing results, not new mathematical discoveries.

The rational replay checker recomputes the complete enclosure; it shares
the interval implementation with the producer. The Taylor estimates,
eta continuation, remainder derivations and Python-to-Lean refinement
are not formally verified by these Lean wrappers. Numerical certificates
are therefore not kernel-checked theorem-memory admissions.

## Prime counting

A finite certificate partitions every integer from 2 through n into a
prime or a composite with a proper prime divisor. The verifier checks
primality in integer order by trial division against earlier certified
primes, checks each composite witness and checks complete coverage.
This is exact finite arithmetic, not a prime-counting asymptotic or
a scalable analytic prime-counting algorithm.

## Verification and limits

```sh
python -m unittest discover -s tests -p 'test_riemann_engine.py' -v
# In the pinned Mathlib checkout with cached dependencies:
lake env lean /path/to/MathOS/formal/AnalyticNumberTheory.lean
```

CI includes independent decimal bracket sanity controls for elementary
functions, the known value zeta(2), overlap of two series routes,
conjugation, critical-strip real point nonvanishing, pole handling,
precision refinement, tampering and known finite prime counts.

There is no fixed application-level precision or term-count ceiling;
slow convergence near the critical strip, high imaginary arguments,
interval dependency, arbitrary-precision arithmetic and memory cost
remain practical limits. The engine does not enumerate or isolate
nontrivial zeros, certify zero counts, implement the Riemann-Siegel
formula, or prove the Riemann hypothesis. Next research steps include
Euler-Maclaurin acceleration, rigorous region enclosures, argument
principle certificates, and formal refinement of analytic estimates.
