"""Exact Z2 character expansion on small open cubical lattices.

Plaquette surfaces are bit masks over F2. Haar integration requires
their boundary to equal the inserted Wilson cycle. No independent
plaquette assumption is made in dimension >=3.
"""
from fractions import Fraction as Q
from itertools import product,combinations
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def geometry(shape):
    if (type(shape) is not list or not 2<=len(shape)<=4
            or any(type(x) is not int or not 1<=x<=2 for x in shape)
            or sum(x==2 for x in shape)>1):
        raise ValueError("open box with sides 1, or one side 2, in dimensions 2..4 required")
    n=len(shape)
    V=list(product(*(range(x+1) for x in shape)))
    E=[(v,i) for v in V for i in range(n) if v[i]<shape[i]]
    index={e:i for i,e in enumerate(E)}
    def shift(v,i):
        return v[:i]+(v[i]+1,)+v[i+1:]
    P=[]
    for v in V:
        for i,j in combinations(range(n),2):
            if v[i]<shape[i] and v[j]<shape[j]:
                p=[(v,i),(v,j),(shift(v,i),j),(shift(v,j),i)]
                P.append((v,i,j,sum(1<<index[e] for e in p)))
    return V,E,P


def _eliminate(columns):
    piv={}
    kernel=[]
    for i,c in enumerate(columns):
        w=1<<i
        while c:
            j=c.bit_length()-1
            if j not in piv:
                piv[j]=(c,w)
                break
            v,u=piv[j]
            c^=v
            w^=u
        if not c:
            kernel.append(w)
    return piv,kernel


def _solve(piv,b):
    w=0
    while b:
        j=b.bit_length()-1
        if j not in piv:
            return None
        c,v=piv[j]
        b^=c
        w^=v
    return w


def _span(generators):
    out=[0]
    for g in generators:
        out += [x^g for x in out]
    return out


def _boundary(P,s):
    b=0
    for i,p in enumerate(P):
        if s>>i&1:
            b^=p[3]
    return b


def _rate(rate):
    r=rational(rate)
    if not 0<=r<1:
        raise ValueError("character rate in [0,1) required")
    return r


def _surface(P,ids):
    if (type(ids) is not list or any(type(i) is not int or not 0<=i<len(P) for i in ids)
            or len(set(ids))!=len(ids)):
        raise ValueError("distinct valid plaquette indices required")
    return sum(1<<i for i in ids)


def _model(shape,rate):
    V,E,P=geometry(shape)
    r=_rate(rate)
    piv,K=_eliminate([p[3] for p in P])
    if len(piv)!=len(E)-len(V)+1 or len(K)>16:
        raise ArithmeticError("cubical cycle rank or enumeration budget failed")
    if any(_boundary(P,k) for k in K):
        raise ArithmeticError("surface kernel failed")
    S=_span(K)
    powers=[r**i for i in range(len(P)+1)]
    def polynomial(b):
        w=_solve(piv,b)
        counts=[0]*(len(P)+1)
        if w is not None:
            for k in S:
                counts[(k^w).bit_count()]+=1
        return counts,sum(c*q for c,q in zip(counts,powers))
    counts,Z=polynomial(0)
    if Z<1:
        raise ArithmeticError("invalid partition function")
    return V,E,P,r,K,counts,Z,polynomial


def measure(shape,rate,surfaces):
    V,E,P,r,K,counts,Z,poly=_model(shape,rate)
    if type(surfaces) is not list or len(surfaces)>32:
        raise ValueError("at most 32 surface insertions required")
    records=[]
    for ids in surfaces:
        b=_boundary(P,_surface(P,ids))
        c,z=poly(b)
        records.append({"surface":ids[:],"boundary_edges":[i for i in range(len(E)) if b>>i&1],
                        "numerator_coefficients":c,"expectation":pack(z/Z)})
    return {"schema":"cubical-z2-character-expansion/v1","shape":shape[:],"rate":pack(r),
            "vertices":len(V),"links":len(E),"plaquettes":[[list(v),i,j] for v,i,j,_ in P],
            "closed_surface_dimension":len(K),"partition_coefficients":counts,
            "normalized_haar_partition":pack(Z),"wilson_observables":records,
            "scope":"exact open finite Z2 gauge measure, not non-Abelian continuum theory"}


def verify_measure(shape,rate,surfaces,c):
    try:
        return _same(c,measure(shape,rate,surfaces))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def marginal(shape,rate,surfaces):
    V,E,P,r,K,counts,Z,poly=_model(shape,rate)
    if type(surfaces) is not list or not 1<=len(surfaces)<=6:
        raise ValueError("1..6 coarse Wilson surfaces required")
    B=[_boundary(P,_surface(P,s)) for s in surfaces]
    n=len(B)
    moments=[]
    for mask in range(1<<n):
        b=0
        for j,e in enumerate(B):
            if mask>>j&1:
                b^=e
        moments.append(poly(b)[1]/Z)
    law=[sum((-1)**((x&m).bit_count())*v for m,v in enumerate(moments))/(1<<n)
         for x in range(1<<n)]
    if min(law)<0 or sum(law)!=1:
        raise ArithmeticError("invalid coarse marginal")
    if any(sum((-1)**((x&m).bit_count())*p for x,p in enumerate(law))!=v
           for m,v in enumerate(moments)):
        raise ArithmeticError("Walsh inversion failed")
    independent=[]
    for x in range(1<<n):
        p=Q(1)
        for j in range(n):
            p*=(1+(-1)**(x>>j&1)*moments[1<<j])/2
        independent.append(p)
    return {"schema":"cubical-z2-coarse-marginal/v1","shape":shape[:],"rate":pack(r),
            "surfaces":surfaces,"moments_by_mask":list(map(pack,moments)),
            "probabilities_by_negative_sign_mask":list(map(pack,law)),
            "product_of_marginals":list(map(pack,independent)),
            "independent":law==independent,
            "product_approximation_tv":pack(sum(abs(a-b) for a,b in zip(law,independent))/2),
            "scope":"exact finite pushforward by Wilson surface products; not assumed closed under a single coupling"}


def verify_marginal(shape,rate,surfaces,c):
    try:
        return _same(c,marginal(shape,rate,surfaces))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
