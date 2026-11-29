"""Smoothed explicit prime-zero formula with conditional zero-tail budget.

Second differences of psi_1 cancel the two affine constant terms of
the classical explicit formula. Prime-side computation is unconditional;
zero-side comparison depends on supplied exhaustive low-zero data and
a valid all-height counting majorant, neither inferred from samples.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.zeta_li_spectral import _log
from mathos.research.zeta_prime_side import prime_powers
from mathos.research.zeta_rectangles import _add,_mul,_scale
from mathos.research.polynomial_forms import _same


def _geometry(x,step,bits):
    x,h=map(rational,(x,step))
    if h<=0 or x-h<=1 or x+h>100000:
        raise ValueError("positive step and 1<x-step<x+step<=100000 required")
    if type(bits) is not int or not 24<=bits<=256:
        raise ValueError("precision 24..256 required")
    return x,h,Grid(bits)


def prime_difference(x,step,bits=64):
    x,h,g=_geometry(x,step,bits)
    powers=prime_powers((x+h).__floor__())
    total=g.box(0)
    for n,p in powers["powers"]:
        weight=max(Q(0),h-abs(x-n))
        if weight:
            total=g.add(total,g.scale_by(g.log_int(p),weight))
    return {"schema":"smoothed-prime-second-difference/v1","x":pack(x),"step":pack(h),
            "bits":bits,"prime_powers":powers,"interval":list(map(pack,total)),
            "scope":"second difference of integrated Chebyshev psi_1"}


def verify_prime(x,step,bits,c):
    try:
        return _same(c,prime_difference(x,step,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def comparison(x,step,cutoff,count_constant,ordinates,trivial_terms=16,bits=64):
    """Conditional explicit formula with positive-height counting bound
    N(u)<=C*u*log(u), all u>=T>=2. Supplied intervals must describe
    ALL positive-height zeros up to T, with multiplicity, on the line.
    The bound on the omitted conjugate-pair contribution is
    8*(x+h)^2*C*(log(T)+2*log(2))/T, times four for the difference.
    """
    x,h,g=_geometry(x,step,bits)
    T,C=map(rational,(cutoff,count_constant))
    if T<2 or C<=0 or type(trivial_terms) is not int or not 1<=trivial_terms<=4096:
        raise ValueError("T>=2, positive count constant and 1..4096 trivial terms required")
    if type(ordinates) is not list or len(ordinates)>4096:
        raise ValueError("at most 4096 ordinate intervals required")
    points=(x-h,x,x+h)
    weights=(1,-2,1)
    total=g.box(0)
    last=Q(0)
    normalized=[]
    for row in ordinates:
        if type(row) is not list or len(row)!=3:
            raise ValueError("expected [lower,upper,multiplicity]")
        l,u=map(rational,row[:2])
        m=row[2]
        if not last<l<=u<=T or type(m) is not int or m<1:
            raise ValueError("ordered disjoint positive intervals and positive multiplicities required")
        last=u
        normalized.append([pack(l),pack(u),m])
        t=g.box(l,u)
        rho=(g.box(Q(1,2)),t)
        den=_mul(g,rho,(g.box(Q(3,2)),t))
        for p,w in zip(points,weights):
            L=_log(g,p)
            sin,cos=g.trig(g.mul(t,L))
            mag=g.exp(g.scale_by(L,Q(3,2)))
            num=(g.mul(mag,cos),g.mul(mag,sin))
            z=g.complex_div(num,den)
            if z is None:
                raise ValueError("insufficient ordinate precision")
            total=g.add(total,g.scale_by(z[0],2*m*w))
    tail=32*(x+h)**2*C*(_log(g,T)[1]+2*g.log_int(2)[1])/T
    trivial=Q(0)
    for k in range(1,trivial_terms+1):
        trivial+=sum(w*p**(1-2*k) for p,w in zip(points,weights))/(2*k*(2*k-1))
    a=x-h
    trivial_tail=2*a**(-2*trivial_terms-1)/(1-a**-2)
    rhs=g.widen(g.sub(g.box(h*h-trivial),total),tail+trivial_tail)
    prime=prime_difference(x,h,bits)
    from mathos.research.analytic_intervals import unpack
    L,U=map(unpack,prime["interval"])
    overlap=max(L,rhs[0])<=min(U,rhs[1])
    return {"schema":"conditional-smoothed-explicit-formula/v1","prime_side":prime,
            "cutoff":pack(T),"count_constant":pack(C),"ordinates":normalized,
            "trivial_terms":trivial_terms,"finite_nontrivial_sum":list(map(pack,total)),
            "finite_trivial_sum":pack(trivial),"zero_tail_upper":pack(tail),
            "trivial_tail_upper":pack(trivial_tail),"conditional_rhs":list(map(pack,rhs)),
            "intervals_overlap":overlap,"low_zero_census_verified":False,
            "global_count_majorant_verified":False,"global_rh_certified":False}


def verify_comparison(x,step,cutoff,count_constant,ordinates,trivial_terms,bits,c):
    try:
        return _same(c,comparison(x,step,cutoff,count_constant,ordinates,trivial_terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
