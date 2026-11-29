"""Lattice Wick counterterms and exact interval chaos moments on an odd torus.

Use normalized counting measure and the same real Fourier Gaussian
coordinates as the continuum torus. The lattice integral is a discrete
average: momentum conservation is modulo N, not exact zero momentum.
"""
from fractions import Fraction as Q
from math import factorial
from mathos.research import gaussian_spatial_scaling as gs
from mathos.research.analytic_intervals import pack,unpack,Grid,rational
from mathos.research.polynomial_forms import _same


def counterterms(mu,N,stencil=0,bits=64):
    u,_,c,g=gs._params(mu,1,N,stencil,bits)
    if N>17:
        raise ValueError("explicit interval counterterm sum capped at N=17")
    from mathos.research.zeta_li_spectral import _pi
    pi=_pi(g)
    K=N//2
    sym={k:gs._symbol(g,pi,Q(1),N,k,c) for k in range(K+1)}
    A={}
    v=g.box(0)
    for x in range(-K,K+1):
        for y in range(-K,K+1):
            d=g.add(sym[abs(x)],sym[abs(y)])
            a=g.div(g.box(1),g.add(g.box(u),d))
            p=x*x+y*y
            lo,hi=max(a[0],1/(u+(1+16*c)*p)),min(a[1],1/(u+Q(p,4)))
            if not 0<lo<=hi:
                raise ArithmeticError("lattice covariance enclosure invalid")
            A[x,y]=(lo,hi)
            v=g.add(v,(lo,hi))
    w=sum((1/(u+x*x+y*y) for x,y in A),Q(0))
    # H4(x,v) = x^4-6v*x^2+3v^2.
    return A,v,w,g


def renormalization(mu,N,stencil=0,bits=64):
    A,v,w,g=counterterms(mu,N,stencil,bits)
    shift=g.sub(g.box(w),v)
    rec=lambda x:list(map(pack,x))
    return {"schema":"lattice-wick-counterterms/v1","sites_per_axis":N,
            "stencil":pack(rational(stencil)),"lattice_variance_interval":rec(v),
            "continuum_square_variance":pack(w),
            "quadratic_counterterm_interval":rec(g.scale_by(v,-6)),
            "constant_counterterm_interval":rec(g.scale_by(g.square(v),3)),
            "change_to_continuum_wick_quadratic_interval":rec(g.scale_by(shift,6)),
            "change_to_continuum_wick_constant_interval":rec(g.scale_by(g.square(shift),3)),
            "physical_mass_renormalization_certified":False,
            "scope":"finite counterterm identity; variance of the actual lattice covariance"}


def verify_renormalization(mu,N,stencil,bits,c):
    try:
        return _same(c,renormalization(mu,N,stencil,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _conv(g,A,B,N=None):
    C={}
    for (x,y),a in A.items():
        for (s,t),b in B.items():
            k=(x+s,y+t)
            if N:
                k=(k[0]%N,k[1]%N)
            C[k]=g.add(C.get(k,(Q(0),Q(0))),g.mul(a,b))
    return C


def moments(mu,N,degree,stencil=0,bits=48):
    if type(degree) is not int or not 1<=degree<=4 or type(N) is not int or N>9:
        raise ValueError("moment cap N=9 and degrees 1..4")
    A,v,w,g=counterterms(mu,N,stencil,bits)
    # Compute the full ordinary convolution, then sum the alias
    # sectors. Independently compute the cyclic convolution.
    D={(0,0):g.box(1)}
    C=D.copy()
    for _ in range(degree):
        D=_conv(g,D,A)
        C=_conv(g,C,A,N)
    exact=D.get((0,0),g.box(0))
    alias=g.box(0)
    for (x,y),b in D.items():
        if (x or y) and x%N==0 and y%N==0:
            alias=g.add(alias,b)
    total=g.add(exact,alias)
    cyc=C.get((0,0),g.box(0))
    lo,hi=max(total[0],cyc[0]),min(total[1],cyc[1])
    if lo>hi:
        raise ArithmeticError("cyclic and ordinary alias sums disagree")
    rec=lambda x:list(map(pack,g.scale_by(x,factorial(degree))))
    return {"schema":"lattice-wick-chaos-alias/v1","sites_per_axis":N,
            "degree":degree,"mean":pack(0),"variance_interval":rec((lo,hi)),
            "spectral_integral_variance_interval":rec(exact),
            "alias_variance_interval":rec(alias),
            "cyclic_replay_interval":rec(cyc),"counterterm_interval":list(map(pack,v)),
            "scope":"actual lattice average versus ordinary integral of spectral interpolation"}


def verify_moments(mu,N,degree,stencil,bits,c):
    try:
        return _same(c,moments(mu,N,degree,stencil,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
