"""Characteristic classes in the known projective-product cohomology ring.

For X=prod CP^{d_i}, use the established integral ring
Z[h_i]/(h_i^(d_i+1)). A supplied list of multidegrees denotes the
split bundle direct sum of tensor powers of hyperplane line bundles.
This does not infer a splitting of an arbitrary vector bundle.
"""
import json
from mathos.research.projective_hodge import _dims


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def _degree(d,v):
    if type(v) is not list or len(v)!=len(d) or any(type(x) is not int for x in v):
        raise ValueError("integer multidegree required")
    return v


def _mul(d,a,b):
    out={}
    for x,c in a.items():
        for y,q in b.items():
            z=tuple(i+j for i,j in zip(x,y))
            if all(i<=j for i,j in zip(z,d)):
                out[z]=out.get(z,0)+c*q
    return {k:v for k,v in out.items() if v}


def _record(a):
    return [[list(m),c] for m,c in sorted(a.items())]


def _line(d,v):
    v=_degree(d,v)
    return {tuple(int(j==i) for j in range(len(d))):c
            for i,c in enumerate(v) if c and d[i]>0}


def chern_classes(dimensions,line_degrees):
    """Integral Chern classes of an explicitly supplied split bundle."""
    d=_dims(dimensions)
    if type(line_degrees) is not list:
        raise ValueError("expected line multidegrees")
    zero=(0,)*len(d)
    total={zero:1}
    for v in line_degrees:
        total=_mul(d,total,{zero:1,**_line(d,v)})
    rank=len(line_degrees)
    return {"schema":"projective-split-chern/v1","dimensions":d,
            "line_degrees":[v[:] for v in line_degrees],"rank":rank,
            "classes":[_record({m:c for m,c in total.items() if sum(m)==k})
                       for k in range(rank+1)]}


def verify_chern(dimensions,line_degrees,c):
    try:
        return _same(c,chern_classes(dimensions,line_degrees))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tensor_lines(dimensions,first,second):
    d=_dims(dimensions)
    a,b=_degree(d,first),_degree(d,second)
    summed=[i+j for i,j in zip(a,b)]
    c=_line(d,a)
    for m,q in _line(d,b).items():
        c[m]=c.get(m,0)+q
    if {m:q for m,q in c.items() if q}!=_line(d,summed):
        raise ArithmeticError("tensor c1 additivity failed")
    return {"schema":"projective-line-tensor/v1","dimensions":d,
            "first":a[:],"second":b[:],"tensor_degree":summed,
            "c1":_record(_line(d,summed))}


def verify_tensor(dimensions,first,second,c):
    try:
        return _same(c,tensor_lines(dimensions,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def whitney_sum(dimensions,first,second):
    d=_dims(dimensions)
    a,b=chern_classes(d,first),chern_classes(d,second)
    c=chern_classes(d,first+second)
    def read(cert):
        return {tuple(m):q for rows in cert["classes"] for m,q in rows}
    if _mul(d,read(a),read(b))!=read(c):
        raise ArithmeticError("Whitney formula failed")
    return {"schema":"projective-whitney-sum/v1","left":a,"right":b,"sum":c}


def verify_whitney(dimensions,first,second,c):
    try:
        return _same(c,whitney_sum(dimensions,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
