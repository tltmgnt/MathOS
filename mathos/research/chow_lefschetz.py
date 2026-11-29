"""Chow and Lefschetz arithmetic on products of projective spaces.

The classical integral Chow/cohomology ring and cycle map for this
family are dependencies. No arbitrary projective variety is inferred.
"""
from fractions import Fraction as Q
from itertools import product
from mathos.research import rational_cohomology as rc, rational_ideals as ri
from mathos.research.operator_states import _psd
from mathos.research.polynomial_forms import _same
from mathos.research.projective_hodge import _dims


def _data(dimensions):
    d=_dims(dimensions)
    from math import prod
    if len(d)>6 or sum(d)>16 or prod(x+1 for x in d)>256:
        raise ValueError("projective product exceeds bounded ring size")
    return d


def _basis(d,p):
    return [m for m in product(*(range(x+1) for x in d)) if sum(m)==p]


def _mul(d,a,b):
    return {m:c for m,c in ri._mul(a,b).items() if all(x<=y for x,y in zip(m,d))}


def _read(d,p,rows):
    a=ri.polynomial(len(d),rows)
    if any(sum(m)!=p for m in a):
        raise ValueError("homogeneous codimension required")
    return {m:c for m,c in a.items() if all(x<=y for x,y in zip(m,d))}


def intersection(dimensions,p,first,q,second):
    d=_data(dimensions)
    if type(p) is not int or type(q) is not int or min(p,q)<0:
        raise ValueError("nonnegative codimensions required")
    a,b=_read(d,p,first),_read(d,q,second)
    c=_mul(d,a,b)
    from mathos.research.analytic_intervals import pack
    return {"schema":"projective-chow-intersection/v1","dimensions":d,
            "codimension":p+q,"first":ri._serialize(a),"second":ri._serialize(b),
            "product":ri._serialize(c),"degree":pack(c.get(tuple(d),0)) if p+q==sum(d) else None,
            "cycle_map_scope":"known Chow ring of projective products"}


def verify_intersection(dimensions,p,first,q,second,c):
    try:
        return _same(c,intersection(dimensions,p,first,q,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def lefschetz(dimensions,codimension,weights):
    d=_data(dimensions)
    D=sum(d)
    p=codimension
    if type(p) is not int or not 0<=2*p<=D:
        raise ValueError("codimension must be in lower half")
    if type(weights) is not list or len(weights)!=len(d) or any(type(w) is not int or w<=0 for w in weights):
        raise ValueError("positive integral ample multidegree required")
    z=(0,)*len(d)
    L={tuple(int(j==i) for j in range(len(d))):Q(w)
       for i,w in enumerate(weights) if d[i]}
    power={z:Q(1)}
    for _ in range(D-2*p):
        power=_mul(d,power,L)
    a,b=_basis(d,p),_basis(d,D-p)
    def mult_matrix(target,P):
        images=[_mul(d,{m:Q(1)},P) for m in a]
        return rc.matrix(len(target),len(a),[[v.get(m,0) for v in images] for m in target])
    A=mult_matrix(b,power)
    rank=rc.rank_certificate(A)
    if len(rank["pivots"])!=len(a) or len(a)!=len(b):
        raise ArithmeticError("hard Lefschetz matrix not invertible")
    B=mult_matrix(_basis(d,D-p+1),_mul(d,power,L))
    R,piv,_=rc._reduce(B)
    K=rc._kernel(R,piv)
    pairing=rc.matrix(len(a),len(a),[[(-1)**p*power.get(tuple(t-x-y for t,x,y in zip(d,u,v)),0)
                                     for v in a] for u in a])
    primitive=rc._mul(rc._transpose(K),rc._mul(pairing,K))
    witness=_psd(primitive)
    if len(rc._reduce(primitive)[1])!=K["cols"]:
        raise ArithmeticError("primitive pairing not positive definite")
    return {"schema":"projective-hard-lefschetz/v1","dimensions":d,"codimension":p,
            "ample_weights":weights[:],"source_basis":list(map(list,a)),
            "target_basis":list(map(list,b)),"lefschetz_matrix":rc._packed(A),
            "rank_certificate":rank,"primitive_kernel":rc._packed(K),
            "signed_primitive_pairing":rc._packed(primitive),"positivity_witness":witness,
            "primitive_dimension":K["cols"],"hard_lefschetz_verified":True,
            "hodge_riemann_verified_in_ring_model":True}


def verify_lefschetz(dimensions,codimension,weights,c):
    try:
        return _same(c,lefschetz(dimensions,codimension,weights))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
