"""Rank-one generator saturation via a finite canonical-height search."""
from fractions import Fraction as Q
from math import gcd,isqrt
from mathos.research import bsd_engine as ec
from mathos.research import split_two_descent as sd
from mathos.research import canonical_heights as ch
from mathos.research.analytic_intervals import Grid,pack,unpack
from mathos.research.polynomial_forms import _same


def saturate(d,point,local_tests,primes,depth=4,bits=48,cap=256):
    if type(cap) is not int or not 1<=cap<=512:
        raise ValueError("height search cap 1..512 required")
    E,_,_=ch._data(d)
    P=ec.point(E,point)
    rank=sd.rank_bounds([-d,0,d],[point],local_tests)
    h=ch.height(d,P,depth,bits)
    T=ec.torsion_bound(E,primes)
    g=Grid(bits)
    threshold=unpack(h["height_interval"][1])/4
    C=unpack(h["duplication_negative_error_upper"])
    bound=g.exp(g.box(threshold+C/3))[1].__floor__()
    record={"schema":"rank-one-generator-saturation/v1","rank":rank,
            "point_height":h,"torsion_bound":T,"search_height_upper":bound,
            "height_threshold":pack(threshold),"search_cap":cap}
    if rank["rank_lower"]!=1 or rank["rank_upper"]!=1 or bound>cap or P is None:
        return dict(record,status="inconclusive",points=[],full_basis_certified=False)
    # If P=mQ+torsion, |m|>=2, then H(Q)<=H(P)/4.
    # Enumerate all reduced x of naive height <= bound.
    rows=[]
    ok=True
    for b in range(1,bound+1):
        for a in range(-bound,bound+1):
            if gcd(a,b)!=1:
                continue
            x=Q(a,b)
            y2=x**3-d*d*x
            if y2<0:
                continue
            u,v=isqrt(y2.numerator),isqrt(y2.denominator)
            if u*u!=y2.numerator or v*v!=y2.denominator:
                continue
            R=(x,Q(u,v))
            torsion=ec.multiply(E,T["divides"],R) is None
            hR=None if torsion else ch.height(d,R,depth,bits)
            if not torsion and unpack(hR["height_interval"][0])<=threshold:
                ok=False
            rows.append({"point":ec._pack_point(R),"torsion":torsion,"height":hR})
    return dict(record,status="generator_modulo_torsion" if ok else "inconclusive",
                points=rows,full_basis_certified=ok)


def verify_saturation(d,point,local_tests,primes,depth,bits,cap,c):
    try:
        return _same(c,saturate(d,point,local_tests,primes,depth,bits,cap))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
