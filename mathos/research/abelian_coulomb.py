"""Exact U(1) Coulomb gauge and compactness on flat tori of period 2*pi.

A real connection is h + sum_k (c_k cos(k.x)+s_k sin(k.x)).
Gauge transformations subtract d chi and integral winding one-forms.
Only the trivial line bundle and finite trigonometric inputs are used.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _dot(a,b):
    return sum((x*y for x,y in zip(a,b)),Q(0))


def _read(h,rows):
    if type(h) is not list or not 2<=len(h)<=4 or type(rows) is not list or len(rows)>512:
        raise ValueError("dimension 2..4 and at most 512 Fourier terms required")
    h=tuple(map(rational,h))
    n=len(h)
    out={}
    for row in rows:
        if type(row) is not list or len(row)!=3:
            raise ValueError("expected [frequency,cosine vector,sine vector]")
        k,c,s=row
        if (type(k) is not list or len(k)!=n or not any(k)
                or any(type(x) is not int or abs(x)>10000 for x in k)
                or any(type(v) is not list or len(v)!=n for v in (c,s))):
            raise ValueError("nonzero bounded integer frequency and two vectors required")
        k=tuple(k)
        c,s=tuple(map(rational,c)),tuple(map(rational,s))
        if k>tuple(-x for x in k):
            k=tuple(-x for x in k)
            s=tuple(-x for x in s)
        a,b=out.get(k,((Q(0),)*n,)*2)
        out[k]=(tuple(x+y for x,y in zip(a,c)),tuple(x+y for x,y in zip(b,s)))
    return h,{k:v for k,v in out.items() if any(v[0]) or any(v[1])}


def _record(modes):
    return [[list(k),list(map(pack,c)),list(map(pack,s))] for k,(c,s) in sorted(modes.items())]


def _fix(h,rows):
    h,P=_read(h,rows)
    winding=[(x+Q(1,2)).numerator//(x+Q(1,2)).denominator for x in h]
    H=tuple(x-m for x,m in zip(h,winding))
    C={}
    chi=[]
    curvature=Q(0)
    for k,(c,s) in sorted(P.items()):
        q=_dot(k,k)
        u,v=_dot(k,c)/q,_dot(k,s)/q
        a=tuple(x-u*y for x,y in zip(c,k))
        b=tuple(x-v*y for x,y in zip(s,k))
        if _dot(k,a) or _dot(k,b):
            raise ArithmeticError("Coulomb condition failed")
        if any(a) or any(b):
            C[k]=a,b
        # d chi has cosine coefficient k*u and sine coefficient k*v.
        chi.append([list(k),pack(-v),pack(u)])
        f=lambda w:[k[i]*w[j]-k[j]*w[i] for i,j in combinations(range(len(k)),2)]
        if f(c)!=f(a) or f(s)!=f(b):
            raise ArithmeticError("curvature changed by gauge transformation")
        F=(_dot(f(c),f(c))+_dot(f(s),f(s)))/2
        if F!=q*(_dot(a,a)+_dot(b,b))/2:
            raise ArithmeticError("Coulomb curvature identity failed")
        curvature+=F
    l2=_dot(H,H)+sum((_dot(a,a)+_dot(b,b))/2 for a,b in C.values())
    return H,C,winding,chi,curvature,l2


def coulomb(harmonic,rows):
    H,C,w,chi,F,L=_fix(harmonic,rows)
    if L>Q(len(H),4)+F:
        raise ArithmeticError("Poincare estimate failed")
    return {"schema":"abelian-torus-coulomb/v1","harmonic":list(map(pack,H)),
            "transverse_modes":_record(C),"gauge_winding":w,"gauge_potential_cos_sin":chi,
            "curvature_l2_squared":pack(F),"connection_l2_squared":pack(L),
            "connection_h1_squared":pack(L+F),
            "uniform_h1_upper":pack(Q(len(H),4)+2*F),
            "scope":"U(1) trivial-bundle Fourier Coulomb gauge, unique representative modulo constant gauge"}


def verify_coulomb(harmonic,rows,c):
    try:
        return _same(c,coulomb(harmonic,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compactness(first_h,first_rows,second_h,second_rows,cutoff,curvature_budget):
    if type(cutoff) is not int or not 1<=cutoff<=10000:
        raise ValueError("positive integral frequency cutoff required")
    H,A,_,_,F,_=_fix(first_h,first_rows)
    K,B,_,_,G,_=_fix(second_h,second_rows)
    M=rational(curvature_budget)
    if len(H)!=len(K) or M<max(F,G):
        raise ValueError("same torus and common squared curvature budget required")
    low=sum((x-y)**2 for x,y in zip(H,K))
    high=Q(0)
    Z=(Q(0),)*len(H)
    for k in A.keys()|B.keys():
        v=sum((x-y)**2 for a,b in zip(A.get(k,(Z,Z)),B.get(k,(Z,Z))) for x,y in zip(a,b))/2
        if _dot(k,k)<=cutoff**2:
            low+=v
        else:
            high+=v
    tail=4*M/cutoff**2
    if high>tail:
        raise ArithmeticError("uniform high-frequency tail estimate failed")
    return {"schema":"abelian-coulomb-compactness/v1","cutoff":cutoff,
            "curvature_budget":pack(M),"low_mode_difference_squared":pack(low),
            "actual_high_mode_difference_squared":pack(high),
            "uniform_high_mode_difference_squared_upper":pack(tail),
            "l2_difference_squared_upper":pack(low+tail),
            "same_gauge_orbit":H==K and A==B,
            "scope":"bounded-curvature U(1) sequence compactness in L2 via Fourier tails, not non-Abelian Uhlenbeck theorem"}


def verify_compactness(first_h,first_rows,second_h,second_rows,cutoff,curvature_budget,c):
    try:
        return _same(c,compactness(first_h,first_rows,second_h,second_rows,cutoff,curvature_budget))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
