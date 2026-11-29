"""Canonical x-height for odd squarefree congruent-number curves.

Use H(P)=lim 4^-n log height(x(2^n P)), twice the convention
using the origin divisor. H is the regulator diagonal convention.
Classical canonical height quadraticity and torsion kernel are inputs.
"""
from fractions import Fraction as Q
from math import gcd
from itertools import permutations
from mathos.research import bsd_engine as ec
from mathos.research.congruent_lfunction import _data
from mathos.research.analytic_intervals import Grid,pack,unpack
from mathos.research.polynomial_forms import _same


def _bounds(d,g):
    return g.log_int(4*d**4)[1],g.log_int(max((1+d*d)**2,4*(1+d*d)))[1]


def _height(P):
    return 1 if P is None else max(abs(P[0].numerator),P[0].denominator)


def height(d,point,depth=5,bits=64):
    E,_,_=_data(d)
    if type(depth) is not int or not 0<=depth<=7 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("depth 0..7, precision 24..128 required")
    P=ec.point(E,point)
    g=Grid(bits)
    C,D=_bounds(d,g)
    seq=[]
    R=P
    for i in range(depth+1):
        seq.append(_height(R))
        if i<depth:
            R=ec._add(E,R,R)
    scale=4**depth
    a=g.scale_by(g.log_int(seq[-1]),Q(1,scale))
    interval=g.box(max(Q(0),a[0]-C/(3*scale)),a[1]+D/(3*scale))
    if R is None:
        interval=g.box(0)
    return {"schema":"congruent-canonical-x-height/v1","curve":E,
            "point":ec._pack_point(P),"depth":depth,"bits":bits,
            "naive_heights":[format(x,"x") for x in seq],
            "duplication_negative_error_upper":pack(C),
            "duplication_positive_error_upper":pack(D),
            "height_interval":list(map(pack,interval)),
            "normalization":"limit of 4^-n log H(x(2^n P)); regulator diagonal"}


def verify_height(d,point,depth,bits,c):
    try:
        return _same(c,height(d,point,depth,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _ival(c):
    return tuple(map(unpack,c["height_interval"]))


def regulator(d,points,depth=5,bits=64):
    E,_,_=_data(d)
    if type(points) is not list or len(points)>4:
        raise ValueError("at most four points required")
    ps=[ec.point(E,p) for p in points]
    hs=[height(d,P,depth,bits) for P in ps]
    g=Grid(bits)
    n=len(ps)
    M=[[g.box(0) for _ in ps] for _ in ps]
    sums=[]
    for i in range(n):
        M[i][i]=_ival(hs[i])
        for j in range(i):
            h=height(d,ec._add(E,ps[i],ps[j]),depth,bits)
            sums.append([i,j,h])
            M[i][j]=M[j][i]=g.scale_by(g.sub(g.sub(_ival(h),M[i][i]),M[j][j]),Q(1,2))
    det=g.box(0)
    for p in permutations(range(n)):
        v=g.box(1)
        for i,j in enumerate(p):
            v=g.mul(v,M[i][j])
        sign=(-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))
        det=g.add(det,g.scale_by(v,sign))
    det=g.box(max(0,det[0]),det[1])
    return {"schema":"congruent-height-pairing/v1","heights":hs,"sum_heights":sums,
            "matrix":[[list(map(pack,v)) for v in row] for row in M],
            "determinant_interval":list(map(pack,det)),
            "independence_certified":det[0]>0,
            "full_basis_certified":False}


def verify_regulator(d,points,depth,bits,c):
    try:
        return _same(c,regulator(d,points,depth,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
