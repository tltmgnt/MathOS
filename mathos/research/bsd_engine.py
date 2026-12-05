"""Exact arithmetic research on integral short Weierstrass curves.

This module certifies rational group operations, good-reduction point
counts, local Euler factors and finite Dirichlet coefficients. It makes
no inference of analytic rank from finite data.
"""
from fractions import Fraction
from math import isqrt
from mathos.research.analytic_intervals import rational, pack


def curve(a,b):
    if type(a) is not int or type(b) is not int:
        raise ValueError("integral short Weierstrass coefficients required")
    if 4*a**3+27*b**2==0:
        raise ValueError("singular curve")
    return {"a":a,"b":b}


def _curve(c):
    if type(c) is not dict or set(c)!={"a","b"}:
        raise ValueError("invalid curve record")
    return curve(c["a"],c["b"])


def invariants(c):
    c=_curve(c)
    a,b=c["a"],c["b"]
    d=-16*(4*a**3+27*b**2)
    c4,c6=-48*a,-864*b
    return {"discriminant":d,"c4":c4,"c6":c6,"j":pack(Fraction(c4**3,d))}


def point(c,p):
    c=_curve(c)
    if p is None:
        return None
    if type(p) not in (tuple,list) or len(p)!=2:
        raise ValueError("point must be infinity or two exact rationals")
    x,y=map(rational,p)
    if y*y!=x**3+c["a"]*x+c["b"]:
        raise ValueError("point not on curve")
    return x,y


def _neg(p):
    return None if p is None else (p[0],-p[1])


def _add(c,p,q):
    if p is None:
        return q
    if q is None:
        return p
    x,y=p
    u,v=q
    if x==u and y==-v:
        return None
    slope=(v-y)/(u-x) if x!=u else (3*x*x+c["a"])/(2*y)
    r=slope*slope-x-u
    return point(c,(r,slope*(x-r)-y))


def add(c,p,q):
    c=_curve(c)
    return _add(c,point(c,p),point(c,q))


def multiply(c,n,p):
    c=_curve(c)
    if type(n) is not int:
        raise ValueError("integer multiplier required")
    p=point(c,p)
    if n<0:
        p,n=_neg(p),-n
    out=None
    while n:
        if n&1:
            out=_add(c,out,p)
        n>>=1
        if n:
            p=_add(c,p,p)
    return out


def _pack_point(p):
    return None if p is None else [pack(x) for x in p]


def scalar_certificate(c,n,p):
    c=_curve(c)
    if type(n) is not int:
        raise ValueError("integer multiplier required")
    p=point(c,p)
    base=_neg(p) if n<0 else p
    out=None
    trace=[]
    k=abs(n)
    while k:
        if k&1:
            out=_add(c,out,base)
        trace.append({"bit":k&1,"base":_pack_point(base),"sum":_pack_point(out)})
        k>>=1
        if k:
            base=_add(c,base,base)
    return {"version":"bsd-scalar/v1","curve":c,"n":n,"point":_pack_point(p),
            "trace":trace,"result":_pack_point(out)}


def verify_scalar(c,n,p,cert):
    try:
        return cert==scalar_certificate(c,n,p)
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        return False


def _prime(p):
    if type(p) is not int or p<2:
        return False
    if p%2==0:
        return p==2
    return all(p%d for d in range(3,isqrt(p)+1,2))


def _good(c,p):
    if not _prime(p) or p<5 or invariants(c)["discriminant"]%p==0:
        raise ValueError("requires prime p>=5 of good reduction for this model")


def local_factor(c,p):
    """Count using a square-residue multiplicity table, not p^2 point pairs."""
    c=_curve(c)
    _good(c,p)
    squares={}
    for y in range(p):
        z=y*y%p
        squares[z]=squares.get(z,0)+1
    counts=[squares.get((x*x*x+c["a"]*x+c["b"])%p,0) for x in range(p)]
    total=1+sum(counts)
    t=p+1-total
    if t*t>4*p:
        raise ArithmeticError("Hasse bound failed")
    return {"version":"bsd-good-local/v1","curve":c,"prime":p,
            "fiber_counts":counts,"points":total,"trace":t,"euler_denominator":[1,-t,p]}


def verify_local(c,p,cert):
    """Replay independently using Euler's criterion for each nonzero fiber."""
    try:
        c=_curve(c)
        _good(c,p)
        if type(cert) is not dict or set(cert)!={"version","curve","prime","fiber_counts",
                                                "points","trace","euler_denominator"}:
            return False
        if cert["version"]!="bsd-good-local/v1" or cert["curve"]!=c or cert["prime"]!=p:
            return False
        counts=cert["fiber_counts"]
        if type(counts) is not list or len(counts)!=p:
            return False
        total=1
        for x,count in enumerate(counts):
            z=(x*x*x+c["a"]*x+c["b"])%p
            expected=1 if z==0 else 2 if pow(z,(p-1)//2,p)==1 else 0
            if type(count) is not int or count!=expected:
                return False
            total+=count
        t=p+1-total
        return (cert["points"]==total and cert["trace"]==t and t*t<=4*p
                and cert["euler_denominator"]==[1,-t,p])
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def good_primes(c):
    """Lazy enumeration of model-good primes, with no fixed prime ceiling."""
    c=_curve(c)
    d=invariants(c)["discriminant"]
    p=5
    while True:
        if _prime(p) and d%p:
            yield p
        p+=2


def coefficients(c,factors):
    """Finite Dirichlet coefficients supported on supplied good primes.

    factors is a list of [prime, exponent] pairs. Bad-prime local factors,
    conductor, functional equation and analytic continuation are not inferred.
    """
    c=_curve(c)
    if type(factors) is not list:
        raise ValueError("expected prime powers")
    seen=set()
    value=1
    locals_=[]
    for row in factors:
        if type(row) not in (tuple,list) or len(row)!=2:
            raise ValueError("invalid prime power")
        p,k=row
        if type(p) is not int or p in seen or type(k) is not int or k<1:
            raise ValueError("duplicate prime or invalid exponent")
        seen.add(p)
        local=local_factor(c,p)
        a=local["trace"]
        terms=[1,a]
        for _ in range(2,k+1):
            terms.append(a*terms[-1]-p*terms[-2])
        value*=terms[k]
        locals_.append({"local":local,"exponent":k,"sequence":terms})
    return {"version":"bsd-good-coefficient/v1","curve":c,"locals":locals_,"coefficient":value}


def verify_coefficients(c,factors,cert):
    try:
        c=_curve(c)
        if (type(cert) is not dict or set(cert)!={"version","curve","locals","coefficient"}
                or cert["version"]!="bsd-good-coefficient/v1" or cert["curve"]!=c
                or type(factors) is not list or type(cert["locals"]) is not list
                or len(factors)!=len(cert["locals"])):
            return False
        seen=set()
        value=1
        for (p,k),row in zip(factors,cert["locals"]):
            if (type(p) is not int or p in seen or type(k) is not int or k<1
                    or set(row)!={"local","exponent","sequence"} or row["exponent"]!=k
                    or not verify_local(c,p,row["local"])):
                return False
            seen.add(p)
            seq=row["sequence"]
            a=row["local"]["trace"]
            if (type(seq) is not list or len(seq)!=k+1 or seq[:2]!=[1,a]
                    or any(type(x) is not int for x in seq)):
                return False
            for i in range(2,k+1):
                if seq[i]!=a*seq[i-1]-p*seq[i-2]:
                    return False
            value*=seq[-1]
        return type(cert["coefficient"]) is int and value==cert["coefficient"]
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def torsion_bound(c,primes):
    """Upper bound on rational torsion order using distinct good primes.

    For every prime ell, reduction injects the ell-primary rational
    torsion into E(F_p) when p != ell. Require at least two primes.
    The result is lcm of gcds of all local orders except one, a safe
    (possibly loose) divisibility bound even without full torsion injection.
    """
    from math import gcd,lcm
    c=_curve(c)
    if type(primes) is not list or len(primes)<2 or any(type(p) is not int for p in primes) or len(set(primes))!=len(primes):
        raise ValueError("at least two distinct good primes required")
    locals_=[local_factor(c,p) for p in primes]
    orders=[r["points"] for r in locals_]
    bound=1
    for i in range(len(orders)):
        bound=lcm(bound,gcd(*(orders[:i]+orders[i+1:])))
    return {"version":"bsd-torsion-bound/v1","curve":c,"locals":locals_,"divides":bound}


def verify_torsion_bound(c,primes,cert):
    from math import gcd,lcm
    try:
        c=_curve(c)
        if (type(primes) is not list or len(primes)<2 or any(type(p) is not int for p in primes)
                or len(set(primes))!=len(primes) or set(cert)!={"version","curve","locals","divides"}
                or cert["version"]!="bsd-torsion-bound/v1" or cert["curve"]!=c
                or type(cert["locals"]) is not list or len(cert["locals"])!=len(primes)):
            return False
        if not all(verify_local(c,p,r) for p,r in zip(primes,cert["locals"])):
            return False
        orders=[r["points"] for r in cert["locals"]]
        bound=lcm(*(gcd(*(orders[:i]+orders[i+1:])) for i in range(len(orders))))
        return type(cert["divides"]) is int and cert["divides"]==bound
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def nontorsion_certificate(c,p,primes):
    p=point(c,p)
    bound=torsion_bound(c,primes)
    scalar=scalar_certificate(c,bound["divides"],p)
    return {"version":"bsd-nontorsion/v1","bound":bound,"scalar":scalar,
            "status":"nontorsion" if scalar["result"] is not None else "inconclusive"}


def verify_nontorsion(c,p,primes,cert):
    try:
        if set(cert)!={"version","bound","scalar","status"} or cert["version"]!="bsd-nontorsion/v1":
            return False
        b,s=cert["bound"],cert["scalar"]
        return (verify_torsion_bound(c,primes,b) and verify_scalar(c,b["divides"],p,s)
                and cert["status"]==("nontorsion" if s["result"] is not None else "inconclusive"))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
