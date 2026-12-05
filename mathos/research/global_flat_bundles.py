"""Global flat torus bundles from commuting rational holonomy matrices.

The quotient (R^d x R^r)/Z^d uses (x,v) -> (x+m,rho(m)v).
A representation of the lattice gives a genuine smooth vector bundle
and a flat principal GL(r,R) bundle. No arbitrary cover is assumed.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research.riemannian_jets import _mm,_pack


def _nat(n):
    if type(n) is not int or n<1:
        raise ValueError("positive integer required")
    return n


def _mat(r,a):
    if type(a) is not list or len(a)!=r or any(type(row) is not list or len(row)!=r for row in a):
        raise ValueError("matrix shape mismatch")
    return [list(map(rational,row)) for row in a]


def _id(r):
    return [[Fraction(int(i==j)) for j in range(r)] for i in range(r)]


def _data(d,r,generators,inverses):
    _nat(d)
    _nat(r)
    if (type(generators) is not list or type(inverses) is not list
            or len(generators)!=d or len(inverses)!=d):
        raise ValueError("one generator and inverse per lattice direction")
    gs=[_mat(r,a) for a in generators]
    hs=[_mat(r,a) for a in inverses]
    for g,h in zip(gs,hs):
        if _mm(g,h)!=_id(r) or _mm(h,g)!=_id(r):
            raise ValueError("invalid two-sided inverse")
    for i,g in enumerate(gs):
        for h in gs[i+1:]:
            if _mm(g,h)!=_mm(h,g):
                raise ValueError("lattice generators must commute")
    return gs,hs


def _power(a,n):
    out=_id(len(a))
    while n:
        if n&1:
            out=_mm(out,a)
        n>>=1
        if n:
            a=_mm(a,a)
    return out


def _lattice(d,m):
    if type(m) is not list or len(m)!=d or any(type(x) is not int for x in m):
        raise ValueError("integer lattice displacement required")
    return m


def _rho(r,gs,hs,m):
    out=_id(r)
    for g,h,k in zip(gs,hs,m):
        out=_mm(out,_power(g if k>=0 else h,abs(k)))
    return out


def bundle(d,r,generators,inverses):
    gs,hs=_data(d,r,generators,inverses)
    return {"schema":"flat-torus-bundle/v1","dimension":d,"rank":r,
            "generators":_pack(gs),"inverses":_pack(hs),
            "base":"R^d/Z^d","local_connection":"zero",
            "curvature":"zero","global_flat_sections_not_assumed":True}


def verify_bundle(d,r,generators,inverses,c):
    try:
        return _same(c,bundle(d,r,generators,inverses))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def transition(d,r,generators,inverses,first,second):
    gs,hs=_data(d,r,generators,inverses)
    a,b=_lattice(d,first),_lattice(d,second)
    m=[x+y for x,y in zip(a,b)]
    A,B,C=(_rho(r,gs,hs,k) for k in (a,b,m))
    if _mm(A,B)!=C:
        raise ArithmeticError("transition cocycle failed")
    return {"schema":"flat-torus-transition/v1","bundle":bundle(d,r,generators,inverses),
            "first":a[:],"second":b[:],"sum":m,"first_transition":_pack(A),
            "second_transition":_pack(B),"composite":_pack(C)}


def verify_transition(d,r,generators,inverses,first,second,c):
    try:
        return _same(c,transition(d,r,generators,inverses,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def parallel_sections(d,r,generators,inverses):
    """Global parallel sections are the joint fixed vectors of holonomy."""
    from mathos.research import rational_cohomology as rc
    gs,hs=_data(d,r,generators,inverses)
    A=rc.matrix(d*r,r,[[g[i][j]-int(i==j) for j in range(r)]
                        for g in gs for i in range(r)])
    reduced,pivots,_=rc._reduce(A)
    K=rc._kernel(reduced,pivots)
    if rc._mul(A,K)!=rc._zeros(d*r,K["cols"]):
        raise ArithmeticError("parallel section basis failed")
    return {"schema":"flat-torus-parallel/v1","bundle":bundle(d,r,generators,inverses),
            "dimension":K["cols"],"basis":rc._packed(K)}


def verify_parallel(d,r,generators,inverses,c):
    try:
        return _same(c,parallel_sections(d,r,generators,inverses))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def chart_overlap(d,point,first,second):
    """Coordinate changes between translated lifts of a small quotient chart.
    Choose an open cube of side <1 around the given lift x; its image
    is injective under the quotient. Translates of that lift by -a and
    -b give two charts on the same open subset, with identity Jacobian.
    """
    _nat(d)
    a,b=_lattice(d,first),_lattice(d,second)
    if type(point) is not list or len(point)!=d:
        raise ValueError("point dimension mismatch")
    x=list(map(rational,point))
    return {"schema":"flat-torus-chart-change/v1","lift":_pack(x),
            "first_origin":a[:],"second_origin":b[:],
            "first_coordinates":_pack([u-i for u,i in zip(x,a)]),
            "second_coordinates":_pack([u-i for u,i in zip(x,b)]),
            "translation":[i-j for i,j in zip(a,b)],"jacobian":_pack(_id(d))}


def verify_chart(d,point,first,second,c):
    try:
        return _same(c,chart_overlap(d,point,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
