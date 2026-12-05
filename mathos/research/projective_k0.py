"""Integral K0 ring of projective products and exact rational HRR.

Use the projective bundle formula with u_i=[O(1)]-1. No arbitrary
bundle resolution or higher algebraic K-group is inferred.
"""
from fractions import Fraction as Q
from itertools import product
from math import comb,factorial
from mathos.research.chow_lefschetz import _data,_mul
from mathos.research.rational_ideals import polynomial,_serialize
from mathos.research.polynomial_forms import _same
from mathos.research.analytic_intervals import pack


def _read(d,terms):
    a=polynomial(len(d),terms)
    if any(c.denominator!=1 for c in a.values()):
        raise ValueError("integral K0 coefficients required")
    return {m:c for m,c in a.items() if all(x<=y for x,y in zip(m,d))}


def _binom(n,k):
    # use product then divide, valid also for negative n
    from math import prod
    return prod(n-j for j in range(k))//factorial(k)


def line(dimensions,degrees):
    d=_data(dimensions)
    if type(degrees) is not list or len(degrees)!=len(d) or any(type(k) is not int or abs(k)>10000 for k in degrees):
        raise ValueError("bounded integer multidegrees required")
    from math import prod
    a={m:Q(prod(_binom(k,j) for k,j in zip(degrees,m)))
       for m in product(*(range(v+1) for v in d))}
    return {"schema":"projective-k0-line/v1","dimensions":d,"degrees":degrees[:],
            "class":_serialize({m:c for m,c in a.items() if c})}


def _axis(d,i,coeffs):
    return {tuple(j if k==i else 0 for k in range(len(d))):c
            for j,c in enumerate(coeffs) if c}


def _ch(d,a):
    z=(0,)*len(d)
    powers=[]
    for i,n in enumerate(d):
        u=_axis(d,i,[Q(0)]+[Q(1,factorial(j)) for j in range(1,n+1)])
        seq=[{z:Q(1)}]
        for _ in range(n):
            seq.append(_mul(d,seq[-1],u))
        powers.append(seq)
    out={}
    for m,c in a.items():
        v={z:c}
        for seq,j in zip(powers,m):
            v=_mul(d,v,seq[j])
        for k,b in v.items():
            out[k]=out.get(k,Q(0))+b
    return {m:c for m,c in out.items() if c}


def _todd(d):
    z=(0,)*len(d)
    out={z:Q(1)}
    for i,n in enumerate(d):
        # x/(1-exp(-x)) is inverse of sum (-1)^k x^k/(k+1)!.
        seq=[Q(1)]
        for j in range(1,n+1):
            seq.append(-sum(Q((-1)**k,factorial(k+1))*seq[j-k] for k in range(1,j+1)))
        T=_axis(d,i,seq)
        for _ in range(n+1):
            out=_mul(d,out,T)
    return out


def riemann_roch(dimensions,terms):
    d=_data(dimensions)
    a=_read(d,terms)
    ch=_ch(d,a)
    td=_todd(d)
    integral=_mul(d,ch,td).get(tuple(d),Q(0))
    # Independently expand u^m as alternating sums of line bundles.
    # chi(P^n,O(k))=binom(n+k,n); Kunneth multiplies Euler characteristics.
    from math import prod
    chi=sum(c*prod(sum((-1)**(j-k)*comb(j,k)*_binom(n+k,n)
                        for k in range(j+1)) for j,n in zip(m,d)) for m,c in a.items())
    if chi!=integral or integral.denominator!=1:
        raise ArithmeticError("Hirzebruch-Riemann-Roch comparison failed")
    return {"schema":"projective-k0-riemann-roch/v1","dimensions":d,"class":_serialize(a),
            "chern_character":_serialize(ch),"todd_class":_serialize(td),
            "euler_characteristic":int(integral),"top_degree":pack(integral),
            "scope":"classical projective bundle formula, Euler sequence and line cohomology"}


def verify_riemann_roch(dimensions,terms,c):
    try:
        return _same(c,riemann_roch(dimensions,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tensor(dimensions,first,second):
    d=_data(dimensions)
    a,b=_read(d,first),_read(d,second)
    c=_mul(d,a,b)
    if _ch(d,c)!=_mul(d,_ch(d,a),_ch(d,b)):
        raise ArithmeticError("Chern character multiplicativity failed")
    return {"schema":"projective-k0-tensor/v1","dimensions":d,
            "product":_serialize(c),"chern_character":_serialize(_ch(d,c))}


def verify_tensor(dimensions,first,second,c):
    try:
        return _same(c,tensor(dimensions,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
