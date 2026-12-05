"""Jacobi theta and positive-real Gamma enclosures.

Theta convention theta(x)=sum_{n in Z} exp(-pi*n*n*x).
The transformation is a classical Poisson summation identity, not
deduced from finite interval overlap. Gamma uses log convexity and
the recurrence (Gautschi-type bounds), with no complex Gamma claim.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.zeta_li_spectral import _pi,_log
from mathos.research.zeta_rectangles import _params
from mathos.research.polynomial_forms import _same


def _sqrt(g,x):
    from math import isqrt
    n=x*g.scale*g.scale
    k=isqrt(n.numerator//n.denominator)
    return Q(k,g.scale),Q(k if k*k==n else k+1,g.scale)


def _theta(g,x,N,pi):
    total=g.box(1)
    for n in range(1,N+1):
        total=g.add(total,g.scale_by(g.exp(g.scale_by(pi,-x*n*n)),2))
    # (N+1+j)^2 >= (N+1)^2+j*(2N+3).
    c=pi[0]*x
    first=g.exp(g.box(-c*(N+1)**2))[1]
    v=c*(2*N+3)
    tail=2*first*(1+v)/v
    return g.box(total[0],total[1]+tail),tail


def theta(x,terms=8,bits=48):
    x=rational(x)
    _params(terms,bits)
    if x<=0:
        raise ValueError("positive theta argument required")
    g=Grid(bits)
    pi=_pi(g)
    direct,tail=_theta(g,x,terms,pi)
    reflected,other=_theta(g,1/x,terms,pi)
    transformed=g.div(reflected,_sqrt(g,x)) if _sqrt(g,x)[0]>0 else None
    if transformed is not None and max(direct[0],transformed[0])>min(direct[1],transformed[1]):
        raise ArithmeticError("theta transformation intervals disjoint")
    return {"schema":"jacobi-theta-transform/v1","x":pack(x),"terms":terms,"bits":bits,
            "direct":list(map(pack,direct)),"direct_tail":pack(tail),
            "reciprocal_tail":pack(other),
            "transformed":None if transformed is None else list(map(pack,transformed)),
            "scope":"Poisson summation identity with independently enclosed sides"}


def verify_theta(x,terms,bits,c):
    try:
        return _same(c,theta(x,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def gamma(x,terms=64,bits=48):
    """For x=m+u, m>=0, 0<u<=1, use log convexity:
    N! (N+u)^(u-1) <= Gamma(N+u) <= N! N^(u-1).
    Lower follows from Gamma(N+1)<=Gamma(N+u)^u Gamma(N+u+1)^(1-u).
    Divide by prod_{k=0}^{N-1}(u+k) and apply recurrence m times.
    """
    from math import factorial
    x=rational(x)
    _params(terms,bits)
    if not 0<x<=64:
        raise ValueError("positive real Gamma argument <=64 required")
    m=x.__ceil__()-1
    u=x-m
    g=Grid(bits)
    N=terms
    f=Q(factorial(N))
    for k in range(N):
        f/=u+k
    for k in range(m):
        f*=u+k
    z=N+u
    logz=_log(g,z)
    low=g.exp(g.scale_by(logz,u-1))[0]
    high=g.exp(g.scale_by(g.log_int(N),u-1))[1]
    # Gamma(N+u) uses Gamma(N+1)=N!, but interpolation
    # between Gamma(N) and Gamma(N+1) gives (N-1)! N^u.
    # The lower/upper factor is N! times powers as above.
    interval=g.box(f*low,f*high)
    return {"schema":"positive-real-gamma/v1","x":pack(x),"terms":N,"bits":bits,
            "interval":list(map(pack,interval)),"scope":"positive real arguments only"}


def verify_gamma(x,terms,bits,c):
    try:
        return _same(c,gamma(x,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
