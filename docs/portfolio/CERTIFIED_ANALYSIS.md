# Certified mathematical analysis and convergence

This milestone extends #391's universal discrete reasoning to explicit
real sequence and series families and rational polynomial functions.
All numerical witnesses use exact rational arithmetic. The numerical
checker and separate pinned Mathlib contracts have distinct assurance
boundaries.

## Sequence convergence and Cauchy moduli

```python
from mathos.research.certified_convergence import modulus, verify_modulus

s = {"kind":"geometric","amplitude":3,"ratio":"-2/3","limit":"5/7"}
c = modulus(s,"1/1000")
assert verify_modulus(s,"1/1000",c)
d = modulus(s,"1/1000",cauchy=True)
assert verify_modulus(s,"1/1000",d,cauchy=True)
```

The reviewed families are L+a*r^n with |r|<1 and L+a/(n+1)^p
with positive integer p. Their error bounds are respectively
|a|*|r|^n and |a|/(n+1)^p, nonincreasing and tending to zero.
A certificate gives the first N for which the error bound is
strictly less than the requested positive epsilon. Thus every
n>=N satisfies |s(n)-L|<epsilon. For a Cauchy certificate the
majorant is doubled, so the triangle inequality gives
|s(m)-s(n)|<epsilon for every m,n>=N.

The search doubles an upper index then bisects. The verifier
checks the bound at N and, if N>0, its failure at N-1; it does
not enumerate the preceding indices or sample the infinite tail.
Minimality refers to the selected majorant, not necessarily the
optimal actual Cauchy modulus. Negative ratios and zero amplitudes
are allowed. All strict inequalities are evaluated exactly.

## Infinite series and remainder bounds

```python
from mathos.research.certified_convergence import (
    series_modulus, verify_series_modulus, enclose_series, verify_enclosure,
)
s = {"kind":"p_series","amplitude":1,"power":2}
c = series_modulus(s,"1/1000")
assert c["terms"] == 1001
assert verify_series_modulus(s,"1/1000",c)
e = enclose_series(s,100)
assert verify_enclosure(s,100,e)
```

For sum of a*r^j from j=0 with |r|<1, the absolute tail after
N terms is bounded by |a|*|r|^N/(1-|r|). The exact signed sum is
a/(1-r). For sum of a/j^p from j=1 with integer p>1, comparison
of the decreasing function x^-p with its integral gives the
tail bound |a|/((p-1)*N^(p-1)) for N>=1. For N=0 isolate the
first term and integrate from 1, giving |a|*(1+1/(p-1)).
These bounds imply absolute convergence and the Cauchy
condition for the partial sums. The enclosure uses the exact
partial sum plus or minus the tail (one-sided for the p-series).
It does not assert the exact value of a general p-series.

Uniform geometric tails accept established envelopes |a(x)|<=A,
|r(x)|<=rho<1, and return a common tail modulus independent of x.
For the special family of real polynomials a and r on a closed
rational interval, polynomial_geometric checks the envelopes
itself. An unsuccessful sufficient contraction test is inconclusive,
not evidence of nonconvergence.

## Continuity and differentiation

```python
from mathos.research.polynomial_analysis import (
    continuity, verify_continuity, differentiation, verify_differentiation,
    polynomial_geometric, verify_polynomial_geometric,
)
p = [1,-3,2]  # 1-3*x+2*x^2
c = continuity(p,[-2,3],"1/100")
assert verify_continuity(p,[-2,3],"1/100",c)
d = differentiation(p,2,"1/100")
assert verify_differentiation(p,2,"1/100",d)
u = polynomial_geometric([1,1],[0,"1/2"],[-1,1],"1/1000")
assert u["status"] == "uniform_tail"
assert verify_polynomial_geometric([1,1],[0,"1/2"],[-1,1],"1/1000",u)
```

Polynomials are specified by ascending rational coefficients.
For R=max(|left|,|right|), the bound sum |c_i| R^i controls
the absolute value over the whole real interval. The derivative
coefficient majorant L=sum i|c_i|R^(i-1) is a Lipschitz bound
(by factorization of x^i-y^i, or the mean value theorem).
With L>0, delta=epsilon/L yields the strict uniform continuity
condition when |x-y|<delta. Constant polynomials use delta=1.

At a rational point x, the binomial expansion gives the exact
derivative p'(x) and the bound

    |(p(x+h)-p(x))/h-p'(x)| <= B*|h|
    B = sum_i sum_(j=2)^i |c_i| binom(i,j) |x|^(i-j)

for 0<|h|<=1. The modulus is min(1,epsilon/B) when B>0, else 1.
The statements cover real increments, not just rational samples.
The same absolute coefficient bounds certify the polynomial
amplitude and ratio envelopes for the uniform geometric series.

## Assurance and testing

formal/CertifiedAnalysis.lean supplies seven pinned Mathlib
contracts: geometric limit, summability and exact total,
reciprocal limit, p-series summability, polynomial derivative,
and a Cauchy triangle estimate. The first six reuse existing
library theorems; the final estimate uses elementary algebra.
They do not formally refine the Python majorants, rational
encoding, index search, integral remainder bound, or uniform
convergence certificate. No numerical evidence is automatically
admitted into the theorem store.

```sh
python -m unittest discover -s tests -p 'test_certified_analysis.py' -v
# From the pinned Mathlib checkout:
lake env lean /path/to/MathOS/formal/CertifiedAnalysis.lean
```

Regression cases include negative geometric ratios, strict
thresholds, zero sequences, a reciprocal modulus of 10^80,
signed p-series enclosures, uniform polynomial majorants,
constant and degree-300 polynomials, tampering and malformed
inputs. CI must confirm execution. No fixed application-level
precision, sequence index or degree ceiling is introduced.
Exact powers and rational coefficients can grow very large;
p-series partial-sum evaluation enumerates the requested finite
terms and may be expensive. The numerical checker shares
arithmetic with the producer. Arbitrary metric spaces, abstract
completion, general convergence discovery, function-space
topologies and full formal refinement remain outstanding.
No new Millennium Prize theorem is claimed.
