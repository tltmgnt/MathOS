"""Exact Gaussian-rational exterior calculus on diagonal flat complex tori.

Coordinates have period 2*pi; g=sum a_j(dx_j^2+dy_j^2), a_j>0.
Use dz_j,dbar z_j interleaved as an orthogonal complex coframe.
"""
from fractions import Fraction as Q
from itertools import combinations
from math import prod
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same

Z=(Q(0),Q(0))
ONE=(Q(1),Q(0))
I=(Q(0),Q(1))


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def mul(a,b):
    return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]


def scale(a,c):
    return a[0]*c,a[1]*c


def conj(a):
    return a[0],-a[1]


def put(out,w,c):
    v=add(out.get(w,Z),c)
    if v!=Z:
        out[w]=v
    elif w in out:
        del out[w]


def plus(a,b,f=ONE):
    out=a.copy()
    for w,c in b.items():
        put(out,w,mul(c,f))
    return out


def times(a,f):
    return {w:v for w,c in a.items() if (v:=mul(c,f))!=Z}


def wedge(a,j):
    out={}
    for w,c in a.items():
        if j not in w:
            put(out,tuple(sorted((j,)+w)),scale(c,(-1)**sum(k<j for k in w)))
    return out


def contract(a,j):
    return {w[:w.index(j)]+w[w.index(j)+1:]:scale(c,(-1)**w.index(j))
            for w,c in a.items() if j in w}


def record(a):
    return [[list(w),list(map(pack,c))] for w,c in sorted(a.items())]


def weights(metric):
    if type(metric) is not list or not 1<=len(metric)<=4:
        raise ValueError("1..4 positive diagonal metric entries required")
    a=list(map(rational,metric))
    if min(a)<=0:
        raise ValueError("positive metric required")
    return a


def frequency(a,k):
    if type(k) is not list or len(k)!=2*len(a) or any(type(x) is not int or abs(x)>10000 for x in k):
        raise ValueError("bounded integral real frequency required")
    return k


def operators(a,k):
    n=len(a)
    coeff=[(Q((-1)**(j%2)*k[2*(j//2)+1],2),Q(k[2*(j//2)],2)) for j in range(2*n)]
    def differential(v,parity,adjoint=False):
        out={}
        for j in range(parity,2*n,2):
            c=coeff[j]
            if adjoint:
                c=scale(conj(c),2/a[j//2])
            out=plus(out,contract(v,j) if adjoint else wedge(v,j),c)
        return out
    def L(v):
        out={}
        for j,b in enumerate(a):
            out=plus(out,wedge(wedge(v,2*j+1),2*j),(Q(0),b/2))
        return out
    def Lam(v):
        out={}
        for j,b in enumerate(a):
            out=plus(out,contract(contract(v,2*j),2*j+1),(Q(0),-2/b))
        return out
    return (lambda v:differential(v,0),lambda v:differential(v,1),
            lambda v:differential(v,0,True),lambda v:differential(v,1,True),L,Lam)


def identities(metric,k):
    a=weights(metric)
    frequency(a,k)
    n=len(a)
    P,B,Ps,Bs,L,Lam=operators(a,k)
    lam=sum(Q(k[2*j]**2+k[2*j+1]**2)/b for j,b in enumerate(a))
    def d(v):
        return plus(P(v),B(v))
    def ds(v):
        return plus(Ps(v),Bs(v))
    count=0
    for h in range(2*n+1):
        for w in combinations(range(2*n),h):
            v={w:ONE}
            if P(P(v)) or B(B(v)) or plus(P(B(v)),B(P(v))):
                raise ArithmeticError("Dolbeault differential identities failed")
            if plus(Lam(P(v)),P(Lam(v)),(-1,0))!=times(Bs(v),I):
                raise ArithmeticError("first Kaehler commutator failed")
            if plus(Lam(B(v)),B(Lam(v)),(-1,0))!=times(Ps(v),(0,-1)):
                raise ArithmeticError("second Kaehler commutator failed")
            if plus(Lam(L(v)),L(Lam(v)),(-1,0))!=times(v,(n-h,0)):
                raise ArithmeticError("Lefschetz commutator failed")
            for D,S,f in ((P,Ps,lam/2),(B,Bs,lam/2),(d,ds,lam)):
                if plus(D(S(v)),S(D(v)))!=times(v,(f,0)):
                    raise ArithmeticError("Laplacian symbol mismatch")
            count+=1
    return {"schema":"flat-kaehler-modal-identities/v1","metric":list(map(pack,a)),
            "frequency":k[:],"basis_vectors_checked":count,
            "de_rham_eigenvalue":pack(lam),"dolbeault_eigenvalue":pack(lam/2),
            "kaehler_commutators_verified":True,"lefschetz_commutator_verified":True,
            "kahler_form_closed":True,"ricci_flat":True,
            "scope":"constant diagonal metric on compact complex torus; each Fourier symbol exact"}


def verify_identities(metric,k,c):
    try:
        return _same(c,identities(metric,k))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def star(metric,indices):
    """Real Hodge star on a coordinate wedge, with positive dx dy orientation."""
    a=weights(metric)
    n=2*len(a)
    if type(indices) is not list or any(type(j) is not int or not 0<=j<n for j in indices) or indices!=sorted(set(indices)):
        raise ValueError("increasing wedge indices required")
    w=tuple(indices)
    v=tuple(j for j in range(n) if j not in w)
    sign=(-1)**sum(i>j for i in w for j in v)
    volume=prod(a)
    factor=Q(sign)*volume/prod(a[j//2] for j in w)
    reverse=Q((-1)**sum(i>j for i in v for j in w))*volume/prod(a[j//2] for j in v)
    if factor*reverse!=(-1)**(len(w)*len(v)):
        raise ArithmeticError("Hodge star square failed")
    return {"schema":"diagonal-kaehler-real-star/v1","metric":list(map(pack,a)),
            "wedge":indices[:],"complement":list(v),"coefficient":pack(factor),
            "star_square_sign":(-1)**(len(w)*len(v)),"volume_density":pack(volume)}


def verify_star(metric,indices,c):
    try:
        return _same(c,star(metric,indices))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
