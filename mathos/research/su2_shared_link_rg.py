"""Exact shared-link SU(2) Haar elimination and non-Abelian cube identity."""
from fractions import Fraction as Q
from itertools import combinations, permutations
from math import prod
from mathos.research.analytic_intervals import rational, pack
from mathos.research.polynomial_forms import _same
from mathos.research.su2_planar_blocking import _unit, _mul, _inv


def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def _pairings(indices, gram):
    if not indices:
        return Q(1)
    i = indices[0]
    return sum(gram[i][j]*_pairings(indices[1:k]+indices[k+1:],gram)
               for k,j in enumerate(indices[1:],1))


def eliminate(staples, rates):
    """Integrate prod_i(1+t_i <q,s_i>) over uniform q on S^3.

    Each staple is a unit quaternion transporting between the same endpoints
    as q, so <q,s_i>=Re(q s_i^-1) is a normalized plaquette trace.
    Up to six incident faces: a link in a four-dimensional cubic lattice.
    """
    s = [_unit(x) for x in staples]
    t = list(map(rational,rates))
    n = len(s)
    if not 1<=n<=6 or len(t)!=n or max(map(abs,t))>=1:
        raise ValueError("1..6 staples and matching rates of magnitude <1 required")
    gram = [[_dot(a,b) for b in s] for a in s]
    by_order = {k:Q(0) for k in range(0,n+1,2)}
    by_order[0] = Q(1)
    bounds = dict(by_order)
    terms = []
    for k in range(2,n+1,2):
        denom = prod(4+2*j for j in range(k//2))
        pair_count = prod(range(1,k,2))
        for I in combinations(range(n),k):
            coeff = prod(t[i] for i in I)
            val = coeff*_pairings(I,gram)/denom
            bound = abs(coeff)*pair_count/denom
            by_order[k] += val
            bounds[k] += bound
            terms.append({"staple_indices":list(I),"integrated_term":pack(val),
                          "absolute_bound":pack(bound)})
    W = sum(by_order.values())
    point_lower = prod(1-abs(x) for x in t)
    point_upper = prod(1+abs(x) for x in t)
    if not point_lower<=W<=point_upper:
        raise ArithmeticError("positive Haar weight enclosure failed")
    eta = sum(v for k,v in bounds.items() if k)
    high = sum(v for k,v in bounds.items() if k>=4)
    pair = by_order.get(2,Q(0))
    # -log(W)+pair = (-log(1+f)+f) - (f-pair).
    log_rem = high+eta**2/(2*(1-eta)) if eta<1 else None
    return {"schema":"su2-shared-link-haar-elimination/v1","incident_faces":n,
            "effective_weight":pack(W),"uniform_weight_lower":pack(point_lower),
            "uniform_weight_upper":pack(point_upper),"pair_contribution":pack(pair),
            "orders":[[k,pack(by_order[k])] for k in by_order],
            "higher_order_weight_remainder_upper":pack(high),
            "weight_activity_upper":pack(eta),
            "pair_action_approximation_error_upper":None if log_rem is None else pack(log_rem),
            "terms":terms,"scope":"one exact shared-link integral; no repeated general gauge RG closure"}


def verify_eliminate(staples,rates,certificate):
    try:
        return _same(certificate,eliminate(staples,rates))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cube_identity(links):
    """Compare two sequences of adjacent swaps of a body-diagonal path.

    Cube vertices are bit masks; link records (vertex, axis, quaternion)
    point in positive direction. All 12 oriented links are required.
    """
    U = {}
    for v,i,q in links:
        if (type(v) is not int or type(i) is not int or not 0<=v<8 or
                not 0<=i<3 or v&(1<<i) or (v,i) in U):
            raise ValueError("canonical distinct positive cube links required")
        U[v,i] = _unit(q)
    if len(U)!=12:
        raise ValueError("all twelve cube links required")
    one = (Q(1),Q(0),Q(0),Q(0))
    def transport(axes):
        v = 0
        q = one
        for i in axes:
            q = _mul(q,U[v,i])
            v |= 1<<i
        return q
    paths = {p:transport(p) for p in permutations(range(3))}
    routes = [[(0,1,2),(1,0,2),(1,2,0),(2,1,0)],
              [(0,1,2),(0,2,1),(2,0,1),(2,1,0)]]
    products = []
    factors = []
    for route in routes:
        p = one
        row = []
        for a,b in zip(route,route[1:]):
            f = _mul(paths[a],_inv(paths[b]))
            row.append(list(map(pack,f)))
            p = _mul(p,f)
        products.append(p)
        factors.append(row)
    expected = _mul(paths[(0,1,2)],_inv(paths[(2,1,0)]))
    if products!=[expected,expected]:
        raise ArithmeticError("ordered cube holonomy identity failed")
    return {"schema":"su2-ordered-cube-bianchi/v1","transported_face_factors":factors,
            "ordered_products":[list(map(pack,p)) for p in products],
            "body_diagonal_path_ratio":list(map(pack,expected)),
            "scope":"exact ordered cube identity; not an independent plaquette measure"}


def verify_cube(links,certificate):
    try:
        return _same(certificate,cube_identity(links))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cubical_batch(shape, retained_links, targets, rate):
    """Exactly integrate a set of links with no common incident plaquette.

    Link records (vertex coordinates, axis, quaternion) include all and
    only retained positive links. Targets are (vertex coordinates, axis).
    The returned factor multiplies all untouched microscopic plaquettes.
    """
    from itertools import product
    from mathos.research.analytic_intervals import unpack
    if not 2<=len(shape)<=4 or any(type(n) is not int or not 1<=n<=4 for n in shape):
        raise ValueError("open box sides 1..4, dimension 2..4 required")
    t = rational(rate)
    if not 0<=t<1:
        raise ValueError("rate in [0,1) required")
    d = len(shape)
    vertices = list(product(*(range(n+1) for n in shape)))
    edges = {(v,i) for v in vertices for i in range(d) if v[i]<shape[i]}
    removed = [(tuple(v),i) for v,i in targets]
    if (not removed or any(type(i) is not int or any(type(x) is not int for x in v)
                           or (v,i) not in edges for v,i in removed)
            or len(set(removed))!=len(removed)):
        raise ValueError("distinct valid target links required")
    removed_set = set(removed)
    U = {}
    for v,i,q in retained_links:
        v=tuple(v)
        if (type(i) is not int or any(type(x) is not int for x in v)
                or (v,i) not in edges-removed_set or (v,i) in U):
            raise ValueError("distinct retained positive links required")
        U[v,i]=_unit(q)
    if set(U)!=edges-removed_set:
        raise ValueError("all retained links required")
    def shift(v,i,k=1):
        return v[:i]+(v[i]+k,)+v[i+1:]
    def get(v,i,sign):
        key=(v,i) if sign==1 else (shift(v,i,-1),i)
        if key in removed_set:
            raise ValueError("target links share a plaquette; batch invalid")
        return U[key] if sign==1 else _inv(U[key])
    rows=[]
    for v,i in removed:
        u=shift(v,i)
        staples=[]
        for j in range(d):
            if j==i:
                continue
            for sign in (-1,1):
                if not 0<=v[j]+sign<=shape[j]:
                    continue
                a=shift(v,j,sign)
                z=shift(u,j,sign)
                s=_mul(_mul(get(v,j,sign),get(a,i,1)),get(z,j,-sign))
                staples.append(s)
        c=eliminate(staples,[t]*len(staples))
        rows.append({"target":[list(v),i],"certificate":c})
    factor=prod(unpack(row["certificate"]["effective_weight"]) for row in rows)
    errors=[row["certificate"]["pair_action_approximation_error_upper"] for row in rows]
    error=None if any(e is None for e in errors) else pack(sum(map(unpack,errors)))
    return {"schema":"su2-disjoint-link-cubical-batch/v1","shape":list(shape),
            "stars":rows,"effective_factor":pack(factor),
            "total_pair_action_error_upper":error,
            "scope":"exact simultaneous elimination with no shared target plaquette; untouched factors remain"}


def verify_batch(shape,retained_links,targets,rate,certificate):
    try:
        return _same(certificate,cubical_batch(shape,retained_links,targets,rate))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
