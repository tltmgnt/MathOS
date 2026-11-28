"""Fourier Hodge decomposition on the flat 2*pi-periodic torus.

Gaussian rational coefficients of exp(i k.x) dx_I, with conjugate
symmetry. Positive Hodge Laplacian d delta + delta d has symbol |k|^2.
The finite calculation is exact; the global Hilbert-space extension
uses Fourier completeness and Parseval, as documented.
"""
from fractions import Fraction
from math import comb
from mathos.research import torus_de_rham as td
from mathos.research import polynomial_forms as pf
from mathos.research.analytic_intervals import rational,pack


def _read(n,k,rows):
    td._nat(n)
    td._nat(k)
    if type(rows) is not list:
        raise ValueError("expected Fourier form terms")
    re,im=[],[]
    for row in rows:
        if type(row) is not list or len(row)!=3 or type(row[2]) is not list or len(row[2])!=2:
            raise ValueError("Gaussian rational coefficient required")
        e,w,z=row
        re.append([e,w,z[0]])
        im.append([e,w,z[1]])
    a,b=td._read(n,k,re),td._read(n,k,im)
    for e,w in a.keys()|b.keys():
        other=(tuple(-x for x in e),w)
        if a.get((e,w),0)!=a.get(other,0) or b.get((e,w),0)!=-b.get(other,0):
            raise ValueError("real form requires conjugate symmetry")
    return a,b


def _neg(a):
    return {key:-c for key,c in a.items()}


def _add(a,b):
    return tuple(pf._add(x,y) for x,y in zip(a,b))


def _d(a):
    return _neg(td._d(a[1])),td._d(a[0])


def _i(a):
    out={}
    for (e,w),c in a.items():
        for j,i in enumerate(w):
            pf._insert(out,(e,w[:j]+w[j+1:]),(-1)**j*c*e[i])
    return out


def _delta(a):
    return _i(a[1]),_neg(_i(a[0]))


def _scale(a,divide=False):
    out={}
    for (e,w),c in a.items():
        lam=sum(i*i for i in e)
        if lam:
            out[e,w]=c/lam if divide else c*lam
    return out


def _record(a):
    return [[list(e),list(w),[pack(a[0].get((e,w),0)),pack(a[1].get((e,w),0))]]
            for e,w in sorted(a[0].keys()|a[1].keys())]


def _norm(a):
    return sum((v*v for part in a for v in part.values()),Fraction(0))


def _inner(a,b):
    return sum((v*y.get(key,0) for x,y in zip(a,b) for key,v in x.items()),Fraction(0))


def hodge(n,k,rows):
    a=_read(n,k,rows)
    g=tuple(_scale(x,True) for x in a)
    h=tuple(td._harmonic(x) for x in a)
    primitive=_delta(g)
    coprimitive=_d(g)
    exact=_d(primitive)
    coexact=_delta(coprimitive)
    lap=_add(_d(_delta(a)),_delta(_d(a)))
    if lap!=tuple(_scale(x) for x in a) or _add(_add(h,exact),coexact)!=a:
        raise ArithmeticError("Hodge decomposition failed")
    if any(_inner(x,y) for x,y in ((h,exact),(h,coexact),(exact,coexact))):
        raise ArithmeticError("Hodge orthogonality failed")
    if _d(h)!=({}, {}) or _delta(h)!=({}, {}) or _d(exact)!=({}, {}) or _delta(coexact)!=({}, {}):
        raise ArithmeticError("Hodge differential identities failed")
    if _norm(g)>_norm(a) or _norm(a)!=_norm(h)+_norm(exact)+_norm(coexact):
        raise ArithmeticError("spectral or norm identity failed")
    return {"schema":"flat-torus-hodge/v1","dimension":n,"degree":k,
            "form":_record(a),"laplacian":_record(lap),"green":_record(g),
            "harmonic":_record(h),"exact":_record(exact),"coexact":_record(coexact),
            "primitive":_record(primitive),"coprimitive":_record(coprimitive),
            "harmonic_dimension":comb(n,k) if k<=n else 0,
            "norm_squared":pack(_norm(a)),"closed":_d(a)==({}, {}),
            "positive_spectral_lower_bound":1 if n>0 and k<=n else None}


def verify_hodge(n,k,rows,c):
    try:
        return pf._same(c,hodge(n,k,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def elliptic_estimate(n,k,rows,order):
    """For the mean-zero Green solution, ||Gf||_{H^{s+2}} <= 2||f||_{H^s}.
    Exact squared Fourier norm estimate on the represented input.
    """
    td._nat(order)
    a=_read(n,k,rows)
    g=tuple(_scale(x,True) for x in a)
    def norm(v,s):
        return sum((c*c*(1+sum(i*i for i in e))**s
                    for part in v for (e,w),c in part.items()),Fraction(0))
    e,b=norm(g,order+2),norm(a,order)
    if e>4*b:
        raise ArithmeticError("elliptic estimate failed")
    return {"schema":"flat-torus-elliptic/v1","hodge":hodge(n,k,rows),
            "order":order,"input_squared":pack(b),"green_squared":pack(e),
            "bound_squared":pack(4*b)}


def verify_elliptic(n,k,rows,order,c):
    try:
        return pf._same(c,elliptic_estimate(n,k,rows,order))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def abelian_sector_yang_mills(n,rank,generator,rows):
    """Exact modal Yang-Mills heat flow in a fixed so(rank) direction.

    A(t)=X a(t), with X a constant skew real matrix and delta a=0.
    Since every coefficient lies in span(X), brackets vanish and
    a_k(t)=exp(-|k|^2 t) a_k(0). The exponential is symbolic, not
    a numerical enclosure. Check the equation mode by mode.
    """
    from mathos.research.global_flat_bundles import _mat,_nat
    _nat(rank)
    X=_mat(rank,generator)
    if any(X[i][j]!=-X[j][i] for i in range(rank) for j in range(rank)):
        raise ValueError("real skew-symmetric generator required")
    a=_read(n,1,rows)
    if _delta(a)!=({}, {}):
        raise ValueError("Coulomb condition required")
    lap=_delta(_d(a))
    if lap!=tuple(_scale(x) for x in a):
        raise ArithmeticError("Yang-Mills heat symbol failed")
    normX=sum((v*v for row in X for v in row),Fraction(0))
    by_rate={}
    for part in a:
        for (e,w),c in part.items():
            lam=sum(i*i for i in e)
            by_rate[lam]=by_rate.get(lam,Fraction(0))+c*c
    from mathos.research.riemannian_jets import _pack
    return {"schema":"flat-torus-abelian-sector-yang-mills-flow/v1",
            "dimension":n,"rank":rank,"generator":_pack(X),
            "initial_form":_record(a),
            "modes":[{"frequency":e,"wedge":w,"coefficient":z,
                      "decay_rate":sum(i*i for i in e)} for e,w,z in _record(a)],
            "energy_terms":[{"decay_rate":2*lam,"coefficient":pack(normX*lam*q/2)}
                            for lam,q in sorted(by_rate.items()) if lam and normX*q],
            "energy_model":"sum coefficient * exp(-decay_rate*t), t>=0",
            "scope":"commuting fixed Lie-algebra direction; not general nonabelian flow"}


def verify_yang_mills(n,rank,generator,rows,c):
    try:
        return pf._same(c,abelian_sector_yang_mills(n,rank,generator,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
