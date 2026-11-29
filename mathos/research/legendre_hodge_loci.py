"""Pointwise Hodge loci and divisor witnesses on pairs of Legendre curves.

No inference of an exact period relation from numerical closeness.
Landen's identity and equal parameters give exact isogeny witnesses;
interval arithmetic can rule out other classes but not certify equality.
"""
from fractions import Fraction as Q
from math import isqrt
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.legendre_periods import periods
from mathos.research.polynomial_forms import _same


def _landen(t):
    a=1-t
    u,v=isqrt(a.numerator),isqrt(a.denominator)
    if u*u!=a.numerator or v*v!=a.denominator:
        return None
    s=Q(u,v)
    return ((1-s)/(1+s))**2


def locus(first,second,coefficients,terms=256,bits=64):
    t,u=map(rational,(first,second))
    if type(coefficients) is not list or len(coefficients)!=6:
        raise ValueError("six rational exterior coefficients in order 01,02,03,12,13,23 required")
    a,b,c,d,e,f=map(rational,coefficients)
    A,B=periods(t,terms,bits),periods(u,terms,bits)
    g=Grid(bits)
    r,s=[tuple(map(unpack,P["period_ratio_imaginary"])) for P in (A,B)]
    # Wedge with (x1+i*r*y1) wedge (x2+i*s*y2).
    real=g.sub(g.scale_by(g.mul(r,s),b),g.box(e))
    imag=g.add(g.scale_by(r,c),g.scale_by(s,d))
    def excludes(I):
        return I[0]>0 or I[1]<0
    relation=None
    if t==u:
        relation=(1,1)
    elif _landen(t)==u:
        relation=(2,1)
    elif _landen(u)==t:
        relation=(1,2)
    # First two divisors are projections. Third: pull back point by
    # normalized analytic group homomorphism (z1,z2)->z1+n*z2,
    # where n*s=m*r. Such a map between elliptic curves is algebraic.
    rows=[{"map":["projection",0],"class":[1,0,0,0,0,0]},
          {"map":["projection",1],"class":[0,0,0,0,0,1]}]
    q=Q(0)
    k=Q(0)
    if relation:
        m,n=relation
        rows.append({"map":["sum_isogeny",m,n],"class":[1,0,m,-n,0,m*n]})
        q=c/m
    if t==u==Q(1,2):
        rows.append({"map":["cm_sum"],"class":[1,1,0,0,1,1]})
        k=b
    scalars=[a-q-k,f-(relation[0]*relation[1]*q if relation else 0)-k]
    if relation:
        scalars.append(q)
    if len(rows)==4:
        scalars.append(k)
    v=[sum(z*row["class"][i] for z,row in zip(scalars,rows)) for i in range(6)]
    realized=v==[a,b,c,d,e,f]
    if realized and (excludes(real) or excludes(imag)):
        raise ArithmeticError("algebraic divisor witness contradicts period enclosure")
    status="algebraic_cycle_realized" if realized else "not_hodge" if excludes(real) or excludes(imag) else "inconclusive"
    return {"schema":"legendre-product-hodge-locus/v1","first":A,"second":B,
            "exterior_basis":[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]],
            "input":list(map(pack,(a,b,c,d,e,f))),
            "imaginary_period_ratio_relation":list(relation) if relation else None,
            "real_hodge_residual":list(map(pack,real)),
            "imaginary_hodge_residual":list(map(pack,imag)),
            "divisor_witnesses":rows,"cycle_coordinates":list(map(pack,scalars)) if realized else None,
            "status":status,"complete_hodge_locus_computed":False,
            "scope":"pointwise exact diagonal/Landen/CM witnesses or interval non-Hodge exclusion"}


def verify_locus(first,second,coefficients,terms,bits,c):
    try:
        return _same(c,locus(first,second,coefficients,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
