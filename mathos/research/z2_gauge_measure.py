"""Non-Gaussian Z2 gauge measure on an open rectangular 2D lattice.

Normalized Haar density is prod_p (1+r P_p). A spanning-tree axial
gauge gives independent plaquette variables, each with mean r.
This model has no periodic global plaquette constraint and is not
four-dimensional nonabelian Yang-Mills.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _data(shape,rate):
    if type(shape) is not list or len(shape)!=2 or any(type(x) is not int or x<1 for x in shape):
        raise ValueError("positive rectangular plaquette shape required")
    r=rational(rate)
    if not 0<=r<1:
        raise ValueError("rate must be in [0,1)")
    return *shape,r


def _surface(w,h,cells):
    if type(cells) is not list:
        raise ValueError("plaquette list required")
    out=set()
    for p in cells:
        if (type(p) is not list or len(p)!=2 or any(type(i) is not int for i in p)
                or not 0<=p[0]<w or not 0<=p[1]<h or tuple(p) in out):
            raise ValueError("invalid or duplicate plaquette")
        out.add(tuple(p))
    return out


def _boundary(cells):
    edges=set()
    for x,y in cells:
        for e in ((x,y,0),(x,y+1,0),(x,y,1),(x+1,y,1)):
            if e in edges:
                edges.remove(e)
            else:
                edges.add(e)
    return sorted(edges)


def measure(shape,rate):
    w,h,r=_data(shape,rate)
    vertices=(w+1)*(h+1)
    edges=w*(h+1)+h*(w+1)
    if edges-(vertices-1)!=w*h:
        raise ArithmeticError("axial tree count failed")
    return {"schema":"open-z2-gauge-measure/v1","shape":shape[:],"rate":pack(r),
            "vertices":vertices,"edges":edges,"plaquettes":w*h,
            "gauge_tree_edges":vertices-1,"plaquette_probability_plus":pack((1+r)/2),
            "plaquette_probability_minus":pack((1-r)/2),
            "normalized_haar_partition_function":pack(1),
            "scope":"open 2D Z2 lattice; independent plaquettes in tree gauge"}


def verify_measure(shape,rate,c):
    try:
        return _same(c,measure(shape,rate))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def wilson(shape,rate,surfaces):
    """Expectation of product of boundary Wilson observables.
    Shared plaquettes cancel mod 2, so the expectation is r^area.
    Surfaces need not be connected; their boundaries are Z2 cycles.
    """
    w,h,r=_data(shape,rate)
    if type(surfaces) is not list:
        raise ValueError("list of surfaces required")
    ps=[_surface(w,h,s) for s in surfaces]
    parity=set()
    for s in ps:
        parity.symmetric_difference_update(s)
    return {"schema":"open-z2-wilson/v1","measure":measure(shape,rate),
            "surfaces":[[list(p) for p in sorted(s)] for s in ps],
            "boundaries":[[list(e) for e in _boundary(s)] for s in ps],
            "parity_area":len(parity),"expectation":pack(r**len(parity))}


def verify_wilson(shape,rate,surfaces,c):
    try:
        return _same(c,wilson(shape,rate,surfaces))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def configuration(shape,rate,plaquettes,vertex_gauge):
    """Reconstruct a configuration in axial tree gauge, then apply
    arbitrary vertex signs. Independently check every plaquette.
    Horizontal edges and vertical edges at x=0 form the tree.
    """
    w,h,r=_data(shape,rate)
    def signs(rows,n,m):
        if (type(rows) is not list or len(rows)!=n or any(type(row) is not list or len(row)!=m for row in rows)
                or any(type(v) is not int or v not in (-1,1) for row in rows for v in row)):
            raise ValueError("invalid sign array")
        return rows
    P=signs(plaquettes,w,h)
    G=signs(vertex_gauge,w+1,h+1)
    links={}
    for x in range(w):
        for y in range(h+1):
            links[x,y,0]=1
    for y in range(h):
        v=1
        for x in range(w+1):
            links[x,y,1]=v
            if x<w:
                v*=P[x][y]
    transformed={}
    for (x,y,d),z in links.items():
        X,Y=(x+1,y) if d==0 else (x,y+1)
        transformed[x,y,d]=G[x][y]*z*G[X][Y]
    for x in range(w):
        for y in range(h):
            a=transformed[x,y,0]*transformed[x+1,y,1]*transformed[x,y+1,0]*transformed[x,y,1]
            if a!=P[x][y]:
                raise ArithmeticError("plaquette gauge invariance failed")
    density=Fraction(1)
    for row in P:
        for z in row:
            density*=1+r*z
    return {"schema":"open-z2-configuration/v1","measure":measure(shape,rate),
            "plaquettes":[row[:] for row in P],"gauge":[row[:] for row in G],
            "links":[[list(k),z] for k,z in sorted(transformed.items())],
            "haar_density":pack(density),
            "configuration_probability":pack(density/Fraction(2)**len(links))}


def verify_configuration(shape,rate,plaquettes,vertex_gauge,c):
    try:
        return _same(c,configuration(shape,rate,plaquettes,vertex_gauge))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def block_spin(rate,side):
    """Disjoint side x side plaquette blocks have independent
    product signs, each mean r^(side^2). Exact marginal RG map.
    """
    r=rational(rate)
    if not 0<=r<1 or type(side) is not int or side<1:
        raise ValueError("invalid rate or block side")
    q=r**(side*side)
    return {"schema":"z2-plaquette-block-map/v1","rate":pack(r),"side":side,
            "coarse_rate":pack(q),"coarse_plus":pack((1+q)/2),
            "coarse_minus":pack((1-q)/2)}


def verify_block(rate,side,c):
    try:
        return _same(c,block_spin(rate,side))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
