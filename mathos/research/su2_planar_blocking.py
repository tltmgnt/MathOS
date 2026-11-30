"""Exact SU(2) path covariance and open planar strip character reblocking."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack
from mathos.research.polynomial_forms import _same


def _unit(q):
    a = tuple(map(rational,q))
    if len(a)!=4 or sum(x*x for x in a)!=1:
        raise ValueError("unit rational quaternion required")
    return a


def _mul(p,q):
    a,b,c,d = p
    e,f,g,h = q
    return (a*e-b*f-c*g-d*h,a*f+b*e+c*h-d*g,
            a*g-b*h+c*e+d*f,a*h+b*g-c*f+d*e)


def _inv(p):
    return (p[0],-p[1],-p[2],-p[3])


def path_transport(links,path,gauges):
    """Oriented graph links and arbitrary vertex gauge transformations."""
    U = {}
    for i,j,q in links:
        if type(i) is not int or type(j) is not int or i==j or (i,j) in U:
            raise ValueError("distinct oriented graph links required")
        u = _unit(q)
        U[i,j],U[j,i] = u,_inv(u)
    G = {}
    for i,q in gauges:
        if type(i) is not int or i in G:
            raise ValueError("distinct integer gauge vertices required")
        G[i] = _unit(q)
    p = list(path)
    if len(p)<2 or any(type(i) is not int or i not in G for i in p):
        raise ValueError("path and gauges at all path vertices required")
    a = b = (Q(1),Q(0),Q(0),Q(0))
    for i,j in zip(p,p[1:]):
        if (i,j) not in U:
            raise ValueError("path must follow graph links")
        a = _mul(a,U[i,j])
        b = _mul(b,_mul(_mul(G[i],U[i,j]),_inv(G[j])))
    expected = _mul(_mul(G[p[0]],a),_inv(G[p[-1]]))
    if b!=expected:
        raise ArithmeticError("path covariance identity failed")
    return {"schema":"su2-path-gauge-covariance/v1","coarse_link":list(map(pack,a)),
            "transformed_coarse_link":list(map(pack,b)),
            "endpoint_transformation":list(map(pack,expected)),
            "closed_loop_trace_preserved":p[0]==p[-1] and a[0]==b[0]}


def _density(modes):
    a = {}
    for n,c in modes:
        if type(n) is not int or n<1 or n in a:
            raise ValueError("distinct positive representation indices required")
        a[n] = rational(c)
    if sum(map(abs,a.values()))>=1:
        raise ValueError("positive normalized character weight requires norm <1")
    return {n:c for n,c in a.items() if c}


def _norm(a,w):
    return sum(abs(c)*w**n for n,c in a.items())


def strip_flow(plaquettes,depth,weight=1):
    """Open planar one-row strip, normalized central plaquette densities.

    Densities W(g)=1+sum a_n chi_n(g)/(n+1), with small local character norm.
    Axial gauge makes plaquette increments independent. Adjacent horizontal
    pairs are replaced by rectangular holonomies with convolution density.
    """
    w = rational(weight)
    if w<1 or type(depth) is not int or depth<0:
        raise ValueError("weight >=1 and nonnegative integer depth required")
    A = [_density(p) for p in plaquettes]
    if not A or max(_norm(a,w) for a in A)>=1:
        raise ValueError("nonempty strip and local weighted norm <1 required")
    initial = max(_norm(a,w) for a in A)
    rows = []
    for _ in range(depth):
        if len(A)%2:
            raise ValueError("even plaquette count required at each requested stage")
        eta = max(_norm(a,w) for a in A)
        A = [{n:a[n]*b[n]/(n+1)**2 for n in a.keys() & b.keys() if a[n]*b[n]}
             for a,b in zip(A[::2],A[1::2])]
        new = max(_norm(a,w) for a in A)
        if new>eta**2/(4*w):
            raise ArithmeticError("local character contraction failed")
        rows.append({"plaquette_count":len(A),"max_local_activity_norm":pack(new),
                     "one_step_norm_upper":pack(eta**2/(4*w)),
                     "positive_density_lower":pack(1-new),"normalized_partition":pack(1),
                     "plaquette_densities":[[[n,pack(a[n])] for n in sorted(a)] for a in A]})
    return {"schema":"su2-open-planar-strip-blocking/v1",
            "initial_max_local_activity_norm":pack(initial),"stages":rows,
            "scope":"full independent coarse plaquette densities in axial gauge on an open one-row planar strip; no four-dimensional spatial closure"}


def verify_strip(plaquettes,depth,weight,certificate):
    try:
        return _same(certificate,strip_flow(plaquettes,depth,weight))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
