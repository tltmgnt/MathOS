"""Argument-principle certificates for regularized zeta on rectangles.

Every accepted contour segment has a convex zero-free image enclosure
containing its two rational polygon vertices. Straight-line homotopy
therefore preserves the winding number. Inconclusive is not zero-free.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import Grid,pack,pack_box
from mathos.research.polynomial_forms import _same
from mathos.research import zeta_rectangles as zr


def _point(z):
    return tuple((lo+hi)/2 for lo,hi in z)


def _bounds(p,q):
    return min(p[0],q[0]),max(p[0],q[0]),min(p[1],q[1]),max(p[1],q[1])


def _winding(points):
    """Oriented positive-real-ray crossings, half-open at vertices."""
    w=0
    for p,q in zip(points,points[1:]+points[:1]):
        x,y=p
        u,v=q
        cross=x*v-u*y
        if y<=0<v and cross>0:
            w+=1
        elif v<=0<y and cross<0:
            w-=1
    return w


def count(bounds,terms=32,bits=48,max_depth=8):
    a,b,c,d=zr._rectangle(bounds)
    if a>=b or c>=d:
        raise ValueError("positive area required")
    zr._params(terms,bits)
    if type(max_depth) is not int or not 0<=max_depth<=12:
        raise ValueError("subdivision depth 0..12 required")
    g=Grid(bits)
    logs={n:g.log_int(n) for n in range(1,terms+1)}
    corners=[(a,c),(b,c),(b,d),(a,d)]
    vertices={}
    segments=[]
    unresolved=[]
    def vertex(p):
        if p not in vertices:
            z,_=zr._image(_bounds(p,p),terms,g,logs)
            vertices[p]=_point(z)
        return vertices[p]
    def visit(p,q,depth):
        z,_=zr._image(_bounds(p,q),terms,g,logs)
        x,y=vertex(p),vertex(q)
        hull=tuple((min(lo,u,v),max(hi,u,v)) for (lo,hi),u,v in zip(z,x,y))
        if any(not lo<=0<=hi for lo,hi in hull):
            segments.append({"start":list(map(pack,p)),"end":list(map(pack,q)),
                             "image_hull":pack_box(hull),"polygon_start":list(map(pack,x)),
                             "polygon_end":list(map(pack,y))})
            return True
        if depth==max_depth:
            unresolved.append({"start":list(map(pack,p)),"end":list(map(pack,q)),
                               "image_hull":pack_box(hull)})
            return False
        m=tuple((u+v)/2 for u,v in zip(p,q))
        # Stop at the first unresolved segment, rather than spend
        # exponential work after a certificate is already impossible.
        return visit(p,m,depth+1) and visit(m,q,depth+1)
    record={"schema":"regularized-zeta-winding/v1","bounds":list(map(pack,(a,b,c,d))),
            "terms":terms,"bits":bits,"max_depth":max_depth,
            "scope":"zeros of zeta in Re(s)>-1, counted with multiplicity"}
    for p,q in zip(corners,corners[1:]+corners[:1]):
        if not visit(p,q,0):
            return dict(record,status="inconclusive",zero_count=None,
                        segments=segments,unresolved=unresolved)
    from mathos.research.analytic_intervals import unpack
    polygon=[tuple(map(unpack,s["polygon_start"])) for s in segments]
    w=_winding(polygon)
    if w<0:
        raise ArithmeticError("negative winding for holomorphic function")
    return dict(record,status="certified_count",zero_count=w,
                segments=segments,unresolved=[])


def verify(bounds,terms,bits,max_depth,c):
    try:
        return _same(c,count(bounds,terms,bits,max_depth))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
