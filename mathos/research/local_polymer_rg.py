"""Finite-range Gaussian shells and extensive bounded-cosine polymer expansion.

Rational arithmetic and outward intervals; no global small-activity condition.
The cluster estimates use the classical Kotecky-Preiss theorem.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.polynomial_forms import _same


def covariance(points, shells):
    """Each shell is (range, factors); factor=(variance, full coefficient row).
    Points are distinct integer lattice coordinate tuples. Covariance is a
    sum of positive rank-one matrices, with a certified finite range per shell.
    """
    pts = [tuple(p) for p in points]
    n = len(pts)
    if not n or not pts[0] or len(set(pts)) != n:
        raise ValueError("distinct nonempty lattice points required")
    d = len(pts[0])
    if any(len(p) != d or any(type(x) is not int for x in p) for p in pts):
        raise ValueError("integer lattice coordinates required")
    C = [[Q(0) for _ in pts] for _ in pts]
    for radius, factors in shells:
        if type(radius) is not int or radius < 0:
            raise ValueError("nonnegative integer shell range required")
        for variance, row in factors:
            v = rational(variance)
            a = list(map(rational, row))
            if v < 0 or len(a) != n:
                raise ValueError("nonnegative variance and matching dimension required")
            support = [i for i in range(n) if a[i] and v]
            if any(sum(abs(x-y) for x,y in zip(pts[i],pts[j])) > radius
                   for i in support for j in support):
                raise ValueError("factor exceeds declared shell range")
            for i in support:
                for j in support:
                    C[i][j] += v*a[i]*a[j]
    return C


def _graph(C):
    return [{j for j in range(len(C)) if i != j and C[i][j]}
            for i in range(len(C))]


def budget(degree, coupling, weight=2):
    """KP majorant with a(S)=|S|/2 and an extra size weight >=1."""
    e, w = map(rational,(coupling,weight))
    if type(degree) is not int or degree < 0 or not 0 <= e < 1 or w < 1:
        raise ValueError("invalid degree, coupling or size weight")
    # Number of connected sets of size n containing a site <= D^(2n-2).
    # exp(1/2) < 2; weighted activities <= (2*w*e)^n.
    D = max(1,degree)
    r = 2*w*e
    denominator = 1-D*D*r
    upper = (degree+1)*r/denominator if denominator > 0 else None
    return {"schema":"local-kp-budget/v1","degree":degree,
            "weighted_ratio":pack(D*D*r),
            "kp_per_site_upper":None if upper is None else pack(upper),
            "kp_holds":upper is not None and upper <= Q(1,2),
            "size_weight":pack(w)}


def _moment(C, fields, subset, grid):
    """E prod cos(phi_i+Z_i), by the finite Gaussian Fourier identity."""
    total = grid.box(0)
    for signs in product((-1,1),repeat=len(subset)):
        phase = sum(fields[i]*s for i,s in zip(subset,signs))
        q = sum(C[i][j]*s*t for i,s in zip(subset,signs)
                for j,t in zip(subset,signs))
        if q < 0:
            raise ArithmeticError("negative quadratic variance")
        damp = grid.exp((-q/2,-q/2))
        cos = grid.trig(grid.box(phase))[1]
        total = grid.add(total,grid.mul(damp,cos))
    lo,hi = grid.scale_by(total,Q(1,2**len(subset)))
    return max(Q(-1),lo),min(Q(1),hi)


def _log_coefficients(C, fields, vertices, eps, order, grid):
    """Coefficients of log E prod(1+z*eps*cos), in formal z."""
    Z = [grid.box(1)]
    for k in range(1,order+1):
        total = grid.box(0)
        for S in combinations(vertices,k):
            total = grid.add(total,grid.scale_by(_moment(C,fields,S,grid),eps**k))
        Z.append(total)
    L = [grid.box(0)]
    for k in range(1,order+1):
        total = grid.scale_by(Z[k],k)
        for j in range(1,k):
            total = grid.sub(total,grid.scale_by(grid.mul(L[j],Z[k-j]),j))
        L.append(grid.scale_by(total,Q(1,k)))
    return L


def rooted_increment(points,shells,fields,coupling,root,order=3,weight=2,bits=48):
    """Enclose log Z(V)-log Z(V without root), uniformly in total volume.
    Only the radius order-1 dependency neighborhood is enumerated.
    All activities share coupling magnitude eps; a formal parameter counts
    total polymer size with multiplicity. The omitted cluster tail is
    <= (1/2)*weight^(-order-1) by the weighted KP bound.
    """
    C = covariance(points,shells)
    n = len(C)
    f = list(map(rational,fields))
    e,w = map(rational,(coupling,weight))
    if len(f)!=n or type(root) is not int or not 0<=root<n:
        raise ValueError("invalid field or root")
    if type(order) is not int or order<1 or w<=1:
        raise ValueError("positive order and size weight > 1 required")
    G = _graph(C)
    cert = budget(max(map(len,G)),e,w)
    if not cert["kp_holds"]:
        raise ValueError("local KP sufficient condition not met")
    near = {root}
    for _ in range(order-1):
        near |= {j for i in near for j in G[i]}
    # Explicit computational cap, independent of analytic validity.
    if len(near)>16 or order>8:
        raise ValueError("local enumeration budget exceeded")
    grid = Grid(bits)
    a = _log_coefficients(C,f,sorted(near),e,order,grid)
    b = _log_coefficients(C,f,sorted(near-{root}),e,order,grid)
    delta = [grid.sub(x,y) for x,y in zip(a[1:],b[1:])]
    partial = grid.box(0)
    for x in delta:
        partial = grid.add(partial,x)
    tail = Q(1,2)/w**(order+1)
    full = grid.widen(partial,tail)
    return {"schema":"rooted-cosine-polymer/v1","kp":cert,
            "local_vertices":sorted(near),"order":order,
            "coefficients":[list(map(pack,x)) for x in delta],
            "tail_upper":pack(tail),"interval":list(map(pack,full)),
            "volume_independent_tail":True,
            "scope":"bounded periodic local interaction; no unbounded Wick continuum RG"}


def verify_rooted(points,shells,fields,coupling,root,order,weight,bits,certificate):
    try:
        return _same(certificate,rooted_increment(points,shells,fields,coupling,root,order,weight,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def strip_tail(degree,coupling,order,derivative,weight=2):
    """Uniform single-direction derivative tail on a real background.

    For a direction with max_i |h_i| <= 1, complex |z| <= 1/2 gives
    |cos(phi_i+z*h_i+Z_i)| <= exp(1/2) < 2.
    Cauchy's estimate applied to the weighted cluster tail bounds its
    derivative of the specified order at z=0.
    """
    from math import factorial
    e,w=map(rational,(coupling,weight))
    if (type(order) is not int or order<1 or type(derivative) is not int
            or derivative<0 or w<=1 or e<0 or 2*e>=1):
        raise ValueError("invalid strip budget parameters")
    c=budget(degree,2*e,w)
    if not c["kp_holds"]:
        raise ValueError("complex strip KP sufficient condition not met")
    tail=Q(1,2)/w**(order+1)
    return {"kp":c,"strip_radius":pack(Q(1,2)),
            "direction_sup_norm_upper":pack(1),
            "derivative_order":derivative,
            "derivative_tail_upper":pack(factorial(derivative)*2**derivative*tail)}
