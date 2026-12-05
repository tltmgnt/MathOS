"""Algebraic correspondences and Tate projectors on projective products.

Use the classical Chow presentation and cycle class isomorphism for
products of projective spaces. These are explicit Tate motives, not
a general category of Chow motives or a new Hodge conjecture case.
"""
from fractions import Fraction as Q
from itertools import product
from mathos.research import rational_cohomology as rc, rational_ideals as ri
from mathos.research.chow_lefschetz import _data,_read
from mathos.research.polynomial_forms import _same


def _basis(d):
    return list(product(*(range(x+1) for x in d)))


def _inputs(x,y):
    x,y=_data(x),_data(y)
    if len(_basis(x))*len(_basis(y))>4096:
        raise ValueError("correspondence ring size cap exceeded")
    return x,y


def _action(x,y,a):
    U,V=_basis(x),_basis(y)
    return rc.matrix(len(V),len(U),[[a.get(tuple(d-u for d,u in zip(x,m))+v,0)
                                    for m in U] for v in V])


def _realize(x,y,M):
    U,V=_basis(x),_basis(y)
    if (M["rows"],M["cols"])!=(len(V),len(U)):
        raise ValueError("incorrect graded map dimensions")
    out={}
    for v,row in zip(V,M["entries"]):
        for u,c in zip(U,row):
            if c:
                if sum(u)!=sum(v):
                    raise ValueError("correspondence must preserve codimension")
                out[tuple(d-t for d,t in zip(x,u))+v]=c
    return out


def realize(source,target,matrix):
    x,y=_inputs(source,target)
    M=rc._read(matrix)
    a=_realize(x,y,M)
    if _action(x,y,a)!=M:
        raise ArithmeticError("cycle realization failed")
    return {"schema":"projective-product-cycle-realization/v1","source":x,"target":y,
            "source_basis":list(map(list,_basis(x))),"target_basis":list(map(list,_basis(y))),
            "cycle":ri._serialize(a),"action":rc._packed(M),
            "scope":"degree-preserving maps on explicit projective-product cohomology"}


def verify_realize(source,target,matrix,c):
    try:
        return _same(c,realize(source,target,matrix))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compose(source,middle,target,first,second):
    x,y=_inputs(source,middle)
    _,z=_inputs(middle,target)
    _inputs(x,z)
    a=_read(x+y,sum(x),first)
    b=_read(y+z,sum(y),second)
    out={}
    for m,c in a.items():
        u,v=m[:len(x)],m[len(x):]
        for n,e in b.items():
            w,t=n[:len(y)],n[len(y):]
            if tuple(i+j for i,j in zip(v,w))==tuple(y):
                out[u+t]=out.get(u+t,Q(0))+c*e
    out={m:c for m,c in out.items() if c}
    A,B=_action(x,y,a),_action(y,z,b)
    C=rc._mul(B,A)
    if _action(x,z,out)!=C:
        raise ArithmeticError("correspondence composition mismatch")
    return {"schema":"projective-correspondence-composition/v1",
            "source":x,"middle":y,"target":z,"first":ri._serialize(a),
            "second":ri._serialize(b),"composition":ri._serialize(out),
            "action":rc._packed(C)}


def verify_composition(source,middle,target,first,second,c):
    try:
        return _same(c,compose(source,middle,target,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def projector(dimensions,matrix):
    x,_=_inputs(dimensions,dimensions)
    M=rc._read(matrix)
    a=_realize(x,x,M)
    if rc._mul(M,M)!=M:
        raise ValueError("idempotent required")
    U=_basis(x)
    counts=[]
    for p in range(sum(x)+1):
        indices=[i for i,m in enumerate(U) if sum(m)==p]
        B=rc.matrix(len(indices),len(indices),[[M["entries"][i][j] for j in indices] for i in indices])
        rank=len(rc._reduce(B)[1])
        if sum(B["entries"][i][i] for i in range(len(indices)))!=rank:
            raise ArithmeticError("idempotent trace mismatch")
        counts.append(rank)
    return {"schema":"projective-tate-projector/v1","dimensions":x,"cycle":ri._serialize(a),
            "action":rc._packed(M),"tate_multiplicities":counts,
            "scope":"idempotent in the known projective-product Chow correspondence ring"}


def verify_projector(dimensions,matrix,c):
    try:
        return _same(c,projector(dimensions,matrix))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
