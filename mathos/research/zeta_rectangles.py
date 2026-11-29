"""Uniform enclosures of F(s)=(s-1) zeta(s) for Re(s)>-1.

Composite trapezoid summation gives a holomorphic continuation on this
half-plane, including the removable value F(1)=1. All boxes are rational
and contain the entire image of the supplied complex rectangle.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import Grid,rational,pack,pack_box
from mathos.research.polynomial_forms import _same


def _rectangle(bounds):
    if type(bounds) is not list or len(bounds)!=4:
        raise ValueError("rectangle [real low, real high, imag low, imag high] required")
    a,b,c,d=map(rational,bounds)
    if a>b or c>d or a<=-1:
        raise ValueError("ordered rectangle in Re(s)>-1 required")
    return a,b,c,d


def _params(terms,bits):
    if type(terms) is not int or not 1<=terms<=4096 or type(bits) is not int or not 8<=bits<=256:
        raise ValueError("terms 1..4096 and precision 8..256 required")


def _add(g,z,w):
    return tuple(g.add(a,b) for a,b in zip(z,w))


def _mul(g,z,w):
    a,b=z
    c,d=w
    return g.sub(g.mul(a,c),g.mul(b,d)),g.add(g.mul(a,d),g.mul(b,c))


def _scale(g,z,q):
    return tuple(g.scale_by(a,q) for a in z)


def _norm_upper(a,b,c,d):
    return max(abs(a),abs(b))+max(abs(c),abs(d))


def _image(bounds,N,g,logs):
    a,b,c,d=bounds
    S=(g.box(a-1,b-1),g.box(c,d))
    def power(n,shift=0):
        L=logs[n]
        mag=g.exp(g.mul(g.box(shift-b,shift-a),L))
        sine,cosine=g.trig(g.mul(g.box(-d,-c),L))
        return g.mul(mag,cosine),g.mul(mag,sine)
    total=(g.box(0),g.box(0))
    for n in range(1,N):
        total=_add(g,total,power(n))
    total=_add(g,total,_scale(g,power(N),Fraction(1,2)))
    # Error in trapezoid summation on [N,infinity):
    # |R| <= |s(s+1)|/8 * N^(-Re(s)-1)/(Re(s)+1).
    tail=(_norm_upper(a,b,c,d)*_norm_upper(a+1,b+1,c,d)
          *g.exp(g.scale_by(logs[N],-a-1))[1]/(8*(a+1)))
    total=tuple(g.widen(x,tail) for x in total)
    z=_add(g,_mul(g,S,total),power(N,1))
    return z,tail


def enclose(bounds,terms=32,bits=48):
    B=_rectangle(bounds)
    _params(terms,bits)
    g=Grid(bits)
    logs={n:g.log_int(n) for n in range(1,terms+1)}
    z,tail=_image(B,terms,g,logs)
    excluded=any(not lo<=0<=hi for lo,hi in z)
    return {"schema":"regularized-zeta-rectangle/v1","bounds":list(map(pack,B)),
            "terms":terms,"bits":bits,"trapezoid_tail_upper":pack(tail),
            "regularized_zeta_box":pack_box(z),
            "status":"zero_excluded" if excluded else "inconclusive",
            "scope":"F=(s-1)zeta(s), holomorphic on Re(s)>-1"}


def verify(bounds,terms,bits,c):
    try:
        return _same(c,enclose(bounds,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
