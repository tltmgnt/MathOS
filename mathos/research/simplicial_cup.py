"""Alexander-Whitney cup products on ordered finite simplicial complexes.

Rational cochains use ascending vertex orientation. The product is
associative on cochains and obeys the signed Leibniz rule; graded
commutativity is a cohomology statement, not a cochain identity.
"""
import json
from fractions import Fraction
from mathos.research import rational_cohomology as rc
from mathos.research.simplicial_transport import _faces,_unpack_matrix,_join,_solve
from mathos.research.analytic_intervals import rational,pack


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def _level(levels,k):
    return levels[k] if 0<=k<len(levels) else []


def _vector(levels,k,values):
    if type(k) is not int or k<0 or type(values) is not list or len(values)!=len(_level(levels,k)):
        raise ValueError("invalid degree or cochain length")
    return list(map(rational,values))


def _d(levels,k,a):
    index=dict(zip(_level(levels,k),a))
    return [sum(((-1)**j*index[s[:j]+s[j+1:]] for j in range(len(s))),Fraction(0))
            for s in _level(levels,k+1)]


def _cup(levels,k,l,a,b):
    x=dict(zip(_level(levels,k),a))
    y=dict(zip(_level(levels,l),b))
    return [x[s[:k+1]]*y[s[k:]] for s in _level(levels,k+l)]


def cup(facets,k,l,left,right):
    levels=_faces(facets)
    a,b=_vector(levels,k,left),_vector(levels,l,right)
    ab=_cup(levels,k,l,a,b)
    da,db=_d(levels,k,a),_d(levels,l,b)
    rhs=[x+(-1)**k*y for x,y in zip(_cup(levels,k+1,l,da,b),_cup(levels,k,l+1,a,db))]
    if _d(levels,k+l,ab)!=rhs:
        raise ArithmeticError("Alexander-Whitney Leibniz identity failed")
    result={"schema":"simplicial-rational-cup/v1",
            "faces":[[list(s) for s in level] for level in levels],
            "degrees":[k,l],"left":[pack(x) for x in a],"right":[pack(x) for x in b],
            "product":[pack(x) for x in ab],"derivative":[pack(x) for x in rhs],
            "both_cocycles":not any(da) and not any(db)}
    if result["both_cocycles"]:
        n=k+l
        dims,ds=rc.simplicial_cochains(facets)
        if n>=len(dims):
            result["class_coordinates"]=[]
            result["primitive"]=[pack(0) for _ in _level(levels,n-1)]
        else:
            c=rc.cohomology(dims,ds)
            h=_unpack_matrix(c["degrees"][n]["harmonic_basis"])
            incoming=ds[n-1] if n else rc._zeros(dims[n],0)
            column=rc.matrix(dims[n],1,[[x] for x in ab])
            q=_solve(_join(incoming,h),column)
            coords=[row[0] for row in q["entries"]]
            result["primitive"]=[pack(x) for x in coords[:incoming["cols"]]]
            result["class_coordinates"]=[pack(x) for x in coords[incoming["cols"]:]]
    return result


def verify_cup(facets,k,l,left,right,c):
    try:
        return _same(c,cup(facets,k,l,left,right))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
