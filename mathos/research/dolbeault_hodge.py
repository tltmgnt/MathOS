"""Finite Fourier Dolbeault Hodge decomposition and elliptic bounds."""
from fractions import Fraction as Q
from math import comb,prod
from mathos.research import kaehler_symbols as ks
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _norm(a,v):
    return sum((c[0]**2+c[1]**2)*prod(2/a[j//2] for j in w) for w,c in v.items())


def _inner(a,v,w):
    out=ks.Z
    for m,c in v.items():
        out=ks.add(out,ks.scale(ks.mul(ks.conj(c),w.get(m,ks.Z)),prod(2/a[j//2] for j in m)))
    return out


def hodge(metric,p,q,rows,order=0):
    a=ks.weights(metric)
    n=len(a)
    if any(type(j) is not int or not 0<=j<=n for j in (p,q)):
        raise ValueError("valid bidegree required")
    if type(order) is not int or not 0<=order<=16 or type(rows) is not list or len(rows)>1024:
        raise ValueError("bounded Sobolev order and Fourier term list required")
    modes={}
    for row in rows:
        if type(row) is not list or len(row)!=3:
            raise ValueError("expected [frequency,wedge,[real,imaginary]]")
        k,w,c=row
        ks.frequency(a,k)
        if (type(w) is not list or any(type(j) is not int or not 0<=j<2*n for j in w)
                or w!=sorted(set(w)) or sum(j%2==0 for j in w)!=p or sum(j%2==1 for j in w)!=q
                or type(c) is not list or len(c)!=2):
            raise ValueError("invalid bidegree or coefficient")
        ks.put(modes.setdefault(tuple(k),{}),tuple(w),tuple(map(rational,c)))
    lower=1/(2*max(a))
    bound=(2+1/lower)**2
    totals=[Q(0)]*6
    records=[]
    for k,v in sorted(modes.items()):
        if not v:
            continue
        _,B,_,Bs,_,_=ks.operators(a,k)
        lam=sum(Q(k[2*j]**2+k[2*j+1]**2)/(2*b) for j,b in enumerate(a))
        H=v if not lam else {}
        G=ks.times(v,(1/lam,0)) if lam else {}
        primitive=Bs(G)
        coprimitive=B(G)
        E=B(primitive)
        C=Bs(coprimitive)
        if ks.plus(ks.plus(H,E),C)!=v or B(H) or Bs(H) or B(E) or Bs(C):
            raise ArithmeticError("Dolbeault Hodge decomposition failed")
        if any(_inner(a,x,y)!=ks.Z for x,y in ((H,E),(H,C),(E,C))):
            raise ArithmeticError("Dolbeault orthogonality failed")
        norms=[_norm(a,x) for x in (v,H,E,C)]
        if norms[0]!=sum(norms[1:]):
            raise ArithmeticError("norm decomposition failed")
        vals=norms+[norms[0]*(1+2*lam)**order,_norm(a,G)*(1+2*lam)**(order+2)]
        totals=[x+y for x,y in zip(totals,vals)]
        records.append({"frequency":list(k),"eigenvalue":pack(lam),"input":ks.record(v),
                        "harmonic":ks.record(H),"green":ks.record(G),"exact":ks.record(E),
                        "coexact":ks.record(C),"primitive":ks.record(primitive),
                        "coprimitive":ks.record(coprimitive)})
    if totals[-1]>bound*totals[-2]:
        raise ArithmeticError("Sobolev estimate failed")
    return {"schema":"flat-dolbeault-hodge/v1","metric":list(map(pack,a)),"bidegree":[p,q],
            "harmonic_dimension":comb(n,p)*comb(n,q),"modes":records,"order":order,
            "norm_squares":list(map(pack,totals[:4])),"input_sobolev_squared":pack(totals[-2]),
            "green_sobolev_squared":pack(totals[-1]),"squared_estimate_constant":pack(bound),
            "positive_spectral_lower_bound":pack(lower),
            "scope":"finite Fourier input; L2 extension uses Parseval and Fourier completeness"}


def verify_hodge(metric,p,q,rows,order,c):
    try:
        return _same(c,hodge(metric,p,q,rows,order))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
