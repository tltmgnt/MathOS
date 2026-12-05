"""Replayable point enclosures of zeta and eta for exact complex arguments.

These are numerical certificates under documented analytic remainder
theorems, not Lean proofs of those theorems or of the Riemann hypothesis.
No inference about a neighborhood follows from a single point enclosure.
"""
from math import isqrt

from mathos.research.analytic_intervals import Grid, rational, pack, unpack, pack_box


def _positive_int(n):
    if type(n) is not int or n<1:
        raise ValueError("expected positive integer term count")


def _contains_zero(a):
    return a[0] <= 0 <= a[1]


def _zero_excluded(z):
    return not all(_contains_zero(a) for a in z)


def _zeta(sigma,t,terms,bits,method):
    _positive_int(terms)
    g = Grid(bits)
    if sigma<=0 or method not in ("dirichlet","eta"):
        raise ValueError("supported domain is Re(s)>0")
    if method=="dirichlet" and sigma<=1:
        raise ValueError("Dirichlet series requires Re(s)>1")
    total = (g.box(0),g.box(0))
    count = terms if method=="dirichlet" else 2*terms
    for n in range(1,count+1):
        value = g.power_complex(n,sigma,t)
        if method=="eta" and n%2==0:
            total = tuple(g.sub(a,b) for a,b in zip(total,value))
        else:
            total = tuple(g.add(a,b) for a,b in zip(total,value))
    if method=="dirichlet":
        # Integral comparison for the absolutely convergent series.
        exponent = g.scale_by(g.log_int(terms),1-sigma)
        tail = g.exp(exponent)[1]/(sigma-1)
    else:
        # Sum paired differences via integral of the complex derivative.
        # The disjoint integration intervals lie in [2N+1,infinity).
        exponent = g.scale_by(g.log_int(count+1),-sigma)
        tail = (sigma+abs(t))*g.exp(exponent)[1]/sigma
    total = (g.widen(total[0],tail),
             g.box(0) if t==0 else g.widen(total[1],tail))
    denominator = None
    zeta = total
    if method=="eta":
        power = g.power_complex(2,sigma-1,t)
        denominator = (g.sub(g.box(1),power[0]),g.neg(power[1]))
        zeta = g.complex_div(total,denominator)
    status = ("denominator_unresolved" if zeta is None else
              "nonzero_enclosed" if _zero_excluded(zeta) else "inconclusive")
    return {"version":"analytic-zeta/v1","sigma":pack(sigma),"t":pack(t),
            "terms":terms,"bits":bits,"method":method,
            "tail_bound":pack(tail),"series_box":pack_box(total),
            "denominator_box":None if denominator is None else pack_box(denominator),
            "zeta_box":None if zeta is None else pack_box(zeta),"status":status}


def enclose_zeta(sigma,t=0,*,terms,bits=48,method="eta"):
    """Produce a rectangle guaranteed by the stated analytic estimates.

    Eta uses terms pairs; Dirichlet uses terms individual terms.
    At a zero or uncertain denominator it does not divide. A box
    containing zero is inconclusive, never a zero certificate.
    """
    return _zeta(rational(sigma),rational(t),terms,bits,method)


def verify_zeta(sigma,t,certificate):
    """Bind the requested point and replay the entire rational calculation."""
    try:
        a,b = rational(sigma),rational(t)
        if unpack(certificate["sigma"])!=a or unpack(certificate["t"])!=b:
            return False
        expected = _zeta(a,b,certificate["terms"],certificate["bits"],certificate["method"])
        return certificate==expected
    except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError):
        return False


def refine_zeta(sigma,t=0,*,terms=16,bits=48,method="eta"):
    """Lazy caller-controlled refinement, with no fixed iteration ceiling."""
    _positive_int(terms)
    Grid(bits)
    while True:
        result = enclose_zeta(sigma,t,terms=terms,bits=bits,method=method)
        yield result
        terms *= 2
        bits *= 2


def prime_count(n):
    """Exact finite prime-counting certificate by prime/composite partition.

    Composite witnesses are proper prime divisors; primes are checked
    by trial division against earlier certified primes up to sqrt(p).
    This enumerates integers through n, not an asymptotic prime estimate.
    """
    if type(n) is not int or n<0:
        raise ValueError("nonnegative integer required")
    primes, composites = [], []
    for m in range(2,n+1):
        divisor = None
        for p in primes:
            if p>isqrt(m):
                break
            if m%p==0:
                divisor=p
                break
        if divisor is None:
            primes.append(m)
        else:
            composites.append([m,divisor])
    return {"version":"prime-count/v1","n":n,"primes":primes,
            "composites":composites,"count":len(primes)}


def verify_prime_count(n,certificate):
    try:
        if (type(n) is not int or n<0 or type(certificate) is not dict
                or set(certificate)!={"version","n","primes","composites","count"}
                or certificate["version"]!="prime-count/v1"
                or type(certificate["n"]) is not int or certificate["n"]!=n):
            return False
        primes,rows = certificate["primes"],certificate["composites"]
        if (type(primes) is not list or type(rows) is not list
                or type(certificate["count"]) is not int or certificate["count"]!=len(primes)):
            return False
        if any(type(p) is not int or not 2<=p<=n for p in primes):
            return False
        if primes!=sorted(set(primes)):
            return False
        # Verify the entire partition inductively in integer order.
        factors={}
        for row in rows:
            if type(row) is not list or len(row)!=2 or any(type(x) is not int for x in row):
                return False
            m,p=row
            if not 2<=m<=n or m in factors or not 1<p<m or m%p:
                return False
            factors[m]=p
        if len(primes)+len(factors)!=max(0,n-1) or set(primes)&set(factors):
            return False
        proven, known = [], set()
        for m in range(2,n+1):
            if m in factors:
                if factors[m] not in known:
                    return False
            else:
                for q in proven:
                    if q>isqrt(m):
                        break
                    if m%q==0:
                        return False
                proven.append(m)
                known.add(m)
        return proven==primes
    except (ValueError,TypeError,KeyError,AttributeError):
        return False
