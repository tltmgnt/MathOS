"""Quantitative countable product topology and scoped weak-star convergence.

The cube [-B,B]^N carries d(x,y)=sum 2^(-j-1) min(1,|x_j-y_j|).
Its product topology is also the weak-star topology on the corresponding
bounded ball of real l-infinity=(l1)*. Certificates are exact arithmetic
and rely on the documented infinite-dimensional mathematical arguments.
"""
import json
from fractions import Fraction
from mathos.research.analytic_intervals import rational, pack, unpack
from mathos.research.infinite_hilbert import _vector, _vrecord


def _same(a, b):
    # JSON equality distinguishes booleans from integers.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def _nat(n):
    if type(n) is not int or n < 0:
        raise ValueError("natural index required")
    return n


def _first(predicate):
    if predicate(0):
        return 0
    lo, hi = 0, 1
    while not predicate(hi):
        lo, hi = hi, 2*hi
    while hi-lo > 1:
        mid = (lo+hi)//2
        if predicate(mid):
            hi = mid
        else:
            lo = mid
    return hi


def cube_net(radius, epsilon):
    B, e = rational(radius), rational(epsilon)
    if B < 0 or e <= 0:
        raise ValueError("nonnegative cube radius and positive tolerance required")
    # Omitted product metric tail is at most 2^(-N).
    N = _first(lambda n: Fraction(1, 2**n) < e/2)
    m = max(1, (4*B/e).__ceil__())
    h = 2*B/m
    tail = Fraction(1, 2**N)
    rounding = h/2
    if tail+rounding >= e:
        raise ArithmeticError("invalid net radius")
    return {"schema": "countable-cube-net/v1", "radius": pack(B),
            "epsilon": pack(e), "dimension": N, "subdivisions": m,
            "spacing": pack(h), "tail_bound": pack(tail),
            "rounding_bound": pack(rounding)}


def verify_net(radius, epsilon, c):
    try:
        return _same(c, cube_net(radius, epsilon))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def locate_prefix(radius, epsilon, prefix, c):
    """Cover every cube vector with the supplied first N coordinates.

    Tail membership in the cube is a stated domain assumption; no
    arbitrary infinite input is accepted or certified by sampling.
    Centers have zero tail, so they belong to the cube.
    """
    if not verify_net(radius, epsilon, c):
        raise ValueError("invalid net")
    if type(prefix) is not list or len(prefix) != c["dimension"]:
        raise ValueError("exact first N coordinates required")
    B, e = rational(radius), rational(epsilon)
    xs = list(map(rational, prefix))
    if any(abs(x)>B for x in xs):
        raise ValueError("coordinate outside cube")
    h, m = unpack(c["spacing"]), c["subdivisions"]
    grid = [0 if h == 0 else ((x+B)/h+Fraction(1,2)).__floor__() for x in xs]
    if any(not 0<=i<=m for i in grid):
        raise ArithmeticError("invalid grid index")
    ys = [-B+i*h for i in grid]
    error = sum((min(1,abs(x-y))/2**(j+1)
                 for j,(x,y) in enumerate(zip(xs,ys))), Fraction(0))
    error += unpack(c["tail_bound"])
    if error>=e:
        raise ArithmeticError("net distance estimate failed")
    return {"schema": "countable-cube-location/v1", "net": c,
            "prefix": [pack(x) for x in xs], "grid_indices": grid,
            "center_prefix": [pack(y) for y in ys],
            "distance_upper_bound": pack(error)}


def verify_location(radius, epsilon, prefix, net, c):
    try:
        return _same(c, locate_prefix(radius, epsilon, prefix, net))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def centers(radius, epsilon, c):
    """Lazy enumeration of zero-tail centers; no fixed grid-size ceiling."""
    if not verify_net(radius, epsilon, c):
        raise ValueError("invalid net")
    B, h = rational(radius), unpack(c["spacing"])
    N, m = c["dimension"], c["subdivisions"]
    # A zero radius cube has exactly one center.
    if B == 0:
        yield [pack(0) for _ in range(N)]
        return
    digits = [0]*N
    while True:
        yield [pack(-B+i*h) for i in digits]
        j = N-1
        while j>=0 and digits[j]==m:
            digits[j]=0
            j-=1
        if j<0:
            return
        digits[j]+=1


def cylinder_modulus(indices, offset=0):
    """All moving spikes a_n e_(n+offset) eventually vanish on a finite cylinder.

    No bound on amplitudes is needed for product convergence. This alone
    is not evidence for weak-star convergence of an unbounded family.
    """
    offset = _nat(offset)
    if type(indices) is not list:
        raise ValueError("expected coordinate list")
    keys = sorted({_nat(i) for i in indices})
    return {"schema": "moving-spike-cylinder/v1", "coordinates": keys,
            "offset": offset, "index": max(0,max(keys,default=-1)+1-offset)}


def verify_cylinder(indices, offset, c):
    try:
        return _same(c, cylinder_modulus(indices, offset))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def _l1_tail(p,a,r,n):
    if n<len(p):
        return sum(map(abs,p[n:]),Fraction(0))+abs(a)/(1-abs(r))
    return abs(a)*abs(r)**(n-len(p))/(1-abs(r))


def weakstar_modulus(bound, test, epsilon, offset=0):
    """For every sequence of real amplitudes |a_n|<=B, moving spikes pair
    to zero against each l1 test. Return a sufficient index for a
    represented geometric-tail l1 test, not an optimal modulus.
    """
    B,e = rational(bound),rational(epsilon)
    offset = _nat(offset)
    p,a,r = _vector(test)  # Same representation, now interpreted in l1.
    if B<0 or e<=0:
        raise ValueError("nonnegative amplitude bound and positive tolerance required")
    N = _first(lambda n: B*_l1_tail(p,a,r,n+offset)<e)
    return {"schema": "moving-spike-weakstar/v1", "bound": pack(B),
            "test": _vrecord(p,a,r), "epsilon": pack(e), "offset": offset,
            "index": N, "pairing_upper_bound": pack(B*_l1_tail(p,a,r,N+offset)),
            "domain": "all amplitudes bounded in absolute value by B"}


def verify_weakstar(bound, test, epsilon, offset, c):
    try:
        return _same(c, weakstar_modulus(bound,test,epsilon,offset))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def unbounded_counterexample(n):
    """2^n e_n converges in product topology but pairs to 1 with y_j=2^-j.

    Each spike belongs to l-infinity, but the sequence is not uniformly
    bounded. This supplies a concrete obstruction to an unqualified
    coordinate-to-weak-star transfer.
    """
    n = _nat(n)
    return {"schema":"unbounded-spike-counterexample/v1","index":n,
            "spike_amplitude":pack(2**n),"test_coordinate":pack(Fraction(1,2**n)),
            "test_l1_norm":pack(2),"pairing":pack(1)}
