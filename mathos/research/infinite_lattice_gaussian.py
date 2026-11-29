"""Massive Gaussian on Z^2, with exact killed-walk finite-volume comparison."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same

STEPS=((1,0),(-1,0),(0,1),(0,-1))


def _point(x):
    if type(x) is not list or len(x)!=2 or any(type(k) is not int or abs(k)>10000 for k in x):
        raise ValueError("two bounded integer coordinates required")
    return tuple(x)


def _distance(x,y):
    return sum(abs(a-b) for a,b in zip(x,y))


def green(mass_squared,source,target,terms,radius=None):
    u=rational(mass_squared)
    x,y=_point(source),_point(target)
    if u<=0 or type(terms) is not int or not 0<=terms<=64:
        raise ValueError("positive squared mass and 0..64 walk steps required")
    if radius is not None and (type(radius) is not int or not 0<=radius<=10000
                               or max(map(abs,x+y))>radius):
        raise ValueError("both sites must lie in the finite square")
    q=4/(u+4)
    p={x:1}
    a=Q(0)
    counts=[]
    for n in range(terms+1):
        c=p.get(y,0)
        counts.append(c)
        a+=Q(c)/(u+4)**(n+1)
        if n==terms:
            break
        nxt={}
        for (i,j),v in p.items():
            for di,dj in STEPS:
                z=(i+di,j+dj)
                if radius is None or max(map(abs,z))<=radius:
                    nxt[z]=nxt.get(z,0)+v
        p=nxt
    distance=_distance(x,y)
    tail=q**max(terms+1,distance)/u
    upper=min(a+tail,q**distance/u)
    if a>upper:
        raise ArithmeticError("walk bound failed")
    boundary=None
    if radius is not None:
        exit_length=2*(radius+1)-max(map(abs,x))-max(map(abs,y))
        boundary=q**max(distance,exit_length)/u
    return {"schema":"massive-z2-green-walk/v1","mass_squared":pack(u),
            "source":source[:],"target":target[:],"radius":radius,"terms":terms,
            "walk_counts":counts,"covariance_interval":list(map(pack,(a,upper))),
            "geometric_tail_upper":pack(tail),"uniform_covariance_upper":pack(q**distance/u),
            "infinite_volume_difference_upper":None if boundary is None else pack(boundary),
            "decay_rate_lower":pack(1-q),"scope":"fixed unit lattice massive Gaussian, Dirichlet exhaustion"}


def verify_green(mass_squared,source,target,terms,radius,c):
    try:
        return _same(c,green(mass_squared,source,target,terms,radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
