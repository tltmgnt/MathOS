"""Rectangular flat tori: exact geodesic witnesses and GH compactness bounds.

A length vector with positive entries is a smooth compact flat torus.
Zero entries are allowed only in GH comparison: delete collapsed axes.
Distances use the Euclidean product of intrinsic circle distances.
The GH upper bounds use common normalized coordinates and l1 majorants.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _lengths(values,allow_zero=False):
    if type(values) is not list:
        raise ValueError("expected side lengths")
    a=list(map(rational,values))
    if any(x<0 or (not allow_zero and x==0) for x in a):
        raise ValueError("positive side lengths required, except explicit collapse")
    return a


def _point(n,p):
    if type(p) is not list or len(p)!=n:
        raise ValueError("point dimension mismatch")
    return list(map(rational,p))


def geodesic(lengths,source,target):
    L=_lengths(lengths)
    x,y=_point(len(L),source),_point(len(L),target)
    # All real lifts differ by lattice vectors; coordinatewise nearest
    # lattice translations minimize the sum of squared displacements.
    k=[((v-u)/l+Fraction(1,2)).__floor__() for l,u,v in zip(L,x,y)]
    delta=[v-u-j*l for l,u,v,j in zip(L,x,y,k)]
    if any(2*abs(t)>l for t,l in zip(delta,L)):
        raise ArithmeticError("nonminimal lattice lift")
    return {"schema":"rectangular-torus-geodesic/v1","lengths":list(map(pack,L)),
            "source":list(map(pack,x)),"target":list(map(pack,y)),
            "lattice_shift":k,"velocity":list(map(pack,delta)),
            "distance_squared":pack(sum(t*t for t in delta)),
            "multiple_minimizers":any(2*abs(t)==l for t,l in zip(delta,L)),
            "injectivity_radius":pack(min(L)/2) if L else None,
            "diameter_squared":pack(sum(l*l for l in L)/4 if L else 0),
            "sectional_curvature":0,"complete":True}


def verify_geodesic(lengths,source,target,c):
    try:
        return _same(c,geodesic(lengths,source,target))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def grid(lengths,epsilon):
    """Finite intrinsic epsilon-net; no grid enumeration required."""
    L=_lengths(lengths)
    e=rational(epsilon)
    if e<=0:
        raise ValueError("positive tolerance required")
    total=sum(L,Fraction(0))
    m=max(1,(total/e).__floor__()+1)
    # Nearest grid in each circle: distance <= l_i/(2m).
    radius=total/(2*m)
    if radius>=e:
        raise ArithmeticError("net radius failed")
    return {"schema":"flat-torus-grid/v1","lengths":list(map(pack,L)),
            "epsilon":pack(e),"subdivisions":m,"center_count":m**len(L),
            "radius_upper":pack(radius)}


def verify_grid(lengths,epsilon,c):
    try:
        return _same(c,grid(lengths,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compare(first,second):
    """GH upper bound from common unit torus coordinates.
    Can compare different effective dimensions by zero padding, without
    asserting homeomorphism. Each coordinate circle distance changes by
    at most |a_i-b_i|/2, giving half the distortion as the GH bound.
    """
    a,b=_lengths(first,True),_lengths(second,True)
    if len(a)!=len(b):
        raise ValueError("aligned coordinates required; explicitly pad with zeros")
    bound=sum((abs(x-y) for x,y in zip(a,b)),Fraction(0))/4
    return {"schema":"rectangular-torus-gh/v1","first":list(map(pack,a)),
            "second":list(map(pack,b)),"dimensions":[sum(x>0 for x in a),sum(x>0 for x in b)],
            "distortion_upper":pack(2*bound),"gh_upper":pack(bound)}


def verify_compare(first,second,c):
    try:
        return _same(c,compare(first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def family_net(d,max_length,epsilon):
    """Quantitative GH total boundedness of aligned tori of <=d dimensions.

    Parameter space [0,L]^d is compact. Rounding each parameter to
    nearest uniform grid controls GH by d*spacing/8. Zero lengths
    include boundary collapse. This does not cover arbitrary metrics.
    """
    L,e=map(rational,(max_length,epsilon))
    if type(d) is not int or d<0 or L<0 or e<=0:
        raise ValueError("invalid family dimension or bounds")
    m=max(1,(d*L/(4*e)).__floor__()+1)
    spacing=L/m
    radius=d*spacing/8
    if radius>=e:
        raise ArithmeticError("family radius failed")
    return {"schema":"rectangular-torus-family-net/v1","dimension":d,
            "max_length":pack(L),"epsilon":pack(e),"subdivisions":m,
            "spacing":pack(spacing),"gh_radius":pack(radius),
            "center_count":(m+1)**d if L else 1}


def locate(d,max_length,epsilon,lengths,c):
    if not _same(c,family_net(d,max_length,epsilon)):
        raise ValueError("invalid family net")
    L=rational(max_length)
    a=_lengths(lengths,True)
    if len(a)!=d or any(x>L for x in a):
        raise ValueError("torus outside parameter box")
    h=L/c["subdivisions"]
    center=[h*((x/h+Fraction(1,2)).__floor__()) if h else Fraction(0) for x in a]
    w=compare(a,center)
    from mathos.research.analytic_intervals import unpack
    if unpack(w["gh_upper"])>unpack(c["gh_radius"]):
        raise ArithmeticError("family net coverage failed")
    return {"schema":"rectangular-torus-family-location/v1","net":c,
            "center":list(map(pack,center)),"comparison":w}


def verify_location(d,max_length,epsilon,lengths,c,w):
    try:
        return _same(w,locate(d,max_length,epsilon,lengths,c))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
