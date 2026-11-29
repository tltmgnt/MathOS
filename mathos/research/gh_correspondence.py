"""Exact finite Gromov-Hausdorff bounds via correspondences.

For nonempty compact metric spaces, d_GH is half the infimum of
correspondence distortion. Here distances are exact rationals and both
carriers are finite. A supplied relation yields an upper bound;
diameter and separated-set obstructions yield lower bounds.
No claim of optimality unless the checked bounds coincide.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _metric(rows):
    if type(rows) is not list or not rows or any(type(r) is not list or len(r)!=len(rows) for r in rows):
        raise ValueError("nonempty square distance matrix required")
    d=[list(map(rational,r)) for r in rows]
    n=len(d)
    for i in range(n):
        for j in range(n):
            if d[i][j]<0 or (d[i][j]==0)!=(i==j) or d[i][j]!=d[j][i]:
                raise ValueError("invalid metric separation or symmetry")
            if any(d[i][j]>d[i][k]+d[k][j] for k in range(n)):
                raise ValueError("triangle inequality fails")
    return d


def _relation(nx,ny,relation):
    if type(relation) is not list:
        raise ValueError("expected correspondence list")
    pairs=set()
    for p in relation:
        if (type(p) is not list or len(p)!=2 or any(type(x) is not int for x in p)
                or not 0<=p[0]<nx or not 0<=p[1]<ny or tuple(p) in pairs):
            raise ValueError("invalid or duplicate correspondence pair")
        pairs.add(tuple(p))
    if {i for i,j in pairs}!=set(range(nx)) or {j for i,j in pairs}!=set(range(ny)):
        raise ValueError("relation must surject onto both spaces")
    return sorted(pairs)


def _diameter(d):
    return max(max(row) for row in d)


def _packing(d,indices,other_size):
    if (type(indices) is not list or any(type(i) is not int or not 0<=i<len(d) for i in indices)
            or len(set(indices))!=len(indices)):
        raise ValueError("invalid packing indices")
    if not indices:
        return Fraction(0)
    if len(indices)<=other_size:
        raise ValueError("packing obstruction requires more points than opposite carrier")
    return min(d[i][j] for i in indices for j in indices if i!=j)/2


def bounds(source,target,relation,source_packing=None,target_packing=None):
    a,b=_metric(source),_metric(target)
    R=_relation(len(a),len(b),relation)
    distortion=max(abs(a[i][k]-b[j][l]) for i,j in R for k,l in R)
    lower=abs(_diameter(a)-_diameter(b))/2
    p=[] if source_packing is None else source_packing
    q=[] if target_packing is None else target_packing
    lower=max(lower,_packing(a,p,len(b)),_packing(b,q,len(a)))
    upper=distortion/2
    if lower>upper:
        raise ArithmeticError("inconsistent GH bounds")
    return {"schema":"finite-gh-bounds/v1",
            "source":[[pack(x) for x in row] for row in a],
            "target":[[pack(x) for x in row] for row in b],
            "relation":[list(x) for x in R],
            "source_packing":p[:],"target_packing":q[:],
            "distortion":pack(distortion),"lower":pack(lower),"upper":pack(upper),
            "exact":lower==upper}


def verify_bounds(source,target,relation,source_packing,target_packing,c):
    try:
        return _same(c,bounds(source,target,relation,source_packing,target_packing))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compose(source,middle,target,first,second):
    """Compose correspondences and check the additive distortion bound."""
    a,b,c=map(_metric,(source,middle,target))
    R=_relation(len(a),len(b),first)
    S=_relation(len(b),len(c),second)
    T=sorted({(i,k) for i,j in R for l,k in S if j==l})
    x=bounds(source,middle,first)
    y=bounds(middle,target,second)
    z=bounds(source,target,[list(p) for p in T])
    from mathos.research.analytic_intervals import unpack
    upper=unpack(x["upper"])+unpack(y["upper"])
    if unpack(z["upper"])>upper:
        raise ArithmeticError("correspondence composition bound failed")
    return {"schema":"finite-gh-composition/v1","first":x,"second":y,"composite":z,
            "sum_upper":pack(upper)}


def verify_composition(source,middle,target,first,second,c):
    try:
        return _same(c,compose(source,middle,target,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
