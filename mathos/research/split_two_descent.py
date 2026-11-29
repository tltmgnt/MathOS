"""Exact 2-descent rank bounds for split integral short Weierstrass curves.

Uses the classical full rational 2-torsion Kummer injection E(Q)/2E(Q)
into pairs of squareclasses. Finite local tests are necessary only:
surviving candidates are an upper bound, not a computed Selmer group.
"""
from fractions import Fraction as Q
from itertools import product
from math import isqrt
from mathos.research import bsd_engine as ec
from mathos.research.polynomial_forms import _same


def _primes(n):
    n=abs(n)
    out=[]
    p=2
    while p*p<=n:
        if n%p==0:
            out.append(p)
            while n%p==0:
                n//=p
        p+=1
    if n>1:
        out.append(n)
    return out


def _data(roots):
    if (type(roots) is not list or len(roots)!=3 or
            any(type(x) is not int or abs(x)>10000 for x in roots) or
            not roots[0]<roots[1]<roots[2] or sum(roots)!=0):
        raise ValueError("ordered distinct integral roots <=10000 in magnitude summing to zero required")
    a,b,c=roots
    E=ec.curve(a*b+a*c+b*c,-a*b*c)
    supports=[_primes((e-f)*(e-g)) for e,f,g in ((a,b,c),(b,a,c),(c,a,b))]
    S=sorted(set().union(*map(set,supports)))
    if len(S)>9:
        raise ValueError("at most nine support primes required")
    return E,supports,S


def _class(x,S):
    if not x:
        raise ValueError("zero is not a squareclass")
    x=Q(x)
    n,d=abs(x.numerator),x.denominator
    out=-1 if x<0 else 1
    for p in S:
        k=0
        while n%p==0:
            n//=p
            k^=1
        while d%p==0:
            d//=p
            k^=1
        if k:
            out*=p
    if isqrt(n)**2!=n or isqrt(d)**2!=d:
        raise ValueError("squareclass outside supported primes")
    return out


def _image(roots,E,S,point):
    P=ec.point(E,point)
    if P is None:
        return [1,1,1]
    x,y=P
    vals=[x-e for e in roots]
    if y==0:
        i=vals.index(0)
        vals[i]=vals[(i+1)%3]*vals[(i+2)%3]
    return [_class(v,S) for v in vals]


def _mask(d,S):
    return int(d<0)+sum(1<<(i+1) for i,p in enumerate(S) if d%p==0)


def _rank(rows):
    pivots={}
    for v in rows:
        while v:
            k=v.bit_length()-1
            if k not in pivots:
                pivots[k]=v
                break
            v^=pivots[k]
    return len(pivots)


def _choices(S):
    out=[1]
    for p in S:
        out+= [p*x for x in out]
    return out


def _local(roots,ds,p,k):
    m=p**k
    # Work with common denominator v and u_i, satisfying
    # d_i u_i^2 + e_i v^2 = d_j u_j^2 + e_j v^2.
    # At least one of v,u_i must be a unit mod p.
    squares={u*u%m for u in range(m)}
    units={u*u%m for u in range(m) if u%p}
    allsets=[{d*s%m for s in squares} for d in ds]
    unitsets=[{d*s%m for s in units} for d in ds]
    for v in squares:
        sets=[{(z+e*v)%m for z in A} for e,A in zip(roots,allsets)]
        common=set.intersection(*sets)
        if common and (v in units or any(common.intersection(
                (z+e*v)%m for z in U) for e,U in zip(roots,unitsets))):
            return True
    return False


def rank_bounds(roots,points,local_tests):
    E,supports,S=_data(roots)
    if type(points) is not list or len(points)>256 or type(local_tests) is not list:
        raise ValueError("point list and local test list required")
    tests=[]
    for row in local_tests:
        if type(row) is not list or len(row)!=2:
            raise ValueError("expected [prime,exponent]")
        p,k=row
        if not ec._prime(p) or p>31 or type(k) is not int or not 1<=k<=4 or p**k>512:
            raise ValueError("prime <=31, modulus <=512 and exponent 1..4 required")
        if (p,k) in tests:
            raise ValueError("duplicate local test")
        tests.append((p,k))
    # Include all rational 2-torsion Kummer images automatically.
    images=[_image(roots,E,S,P) for P in [[e,0] for e in roots]+points]
    width=len(S)+1
    masks=[_mask(a,S)|(_mask(b,S)<<width) for a,b,_ in images]
    lower=max(0,_rank(masks)-2)
    candidates=[]
    for a,b0 in product(_choices(supports[0]),_choices(supports[1])):
        for b in (b0,-b0):
            c=_class(Q(a*b),S)
            if any(c%p==0 and p not in supports[2] for p in S):
                continue
            ds=[a,b,c]
            if all(_local(roots,ds,p,k) for p,k in tests):
                candidates.append(ds)
    if any(ds not in candidates for ds in images):
        raise ArithmeticError("necessary descent test excluded a rational point")
    count=len(candidates)
    upper=count.bit_length()-1-2
    if upper<lower:
        raise ArithmeticError("inconsistent rank bounds")
    return {"schema":"split-two-descent-rank-bounds/v1","curve":E,"roots":roots[:],
            "support_primes":S,"coordinate_supports":supports,"local_tests":local_tests,
            "point_images":images,"image_span_dimension":_rank(masks),
            "surviving_squareclass_triples":candidates,"candidate_count":count,
            "rank_lower":lower,"rank_upper":upper,"rank_exact":lower==upper,
            "full_selmer_group_computed":False,
            "scope":"classical split 2-descent injection and finite necessary local congruences"}


def verify_rank(roots,points,local_tests,c):
    try:
        return _same(c,rank_bounds(roots,points,local_tests))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
