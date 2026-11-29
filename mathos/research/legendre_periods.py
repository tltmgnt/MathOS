"""Legendre periods, Picard-Fuchs system and quantitative cusp limit.

Classical complete elliptic integral and hypergeometric continuation
identities are analytic dependencies, not deduced from finite samples.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.zeta_li_spectral import _pi,_log
from mathos.research.polynomial_forms import _same


def _params(t,terms,bits):
    t=rational(t)
    if not Q(1,1000)<=t<=Q(999,1000):
        raise ValueError("Legendre parameter in [1/1000,999/1000] required")
    if type(terms) is not int or not 4<=terms<=4096 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("terms 4..4096 and precision 24..128 required")
    return t,Grid(bits)


def _jets(g,t,N):
    # F(t)=sum c_n t^n, c_n=(binom(2n,n)/4^n)^2 <=1.
    # Keep n=0..N-1. For k=0,1,2 the tail is bounded by
    # t^(N-k) times sum_j (N+j)^k t^j.
    sums=[g.box(0) for _ in range(3)]
    power=g.box(1)
    c=g.box(1)
    for n in range(N):
        for k in range(min(n,2)+1):
            factor=1 if k==0 else n if k==1 else n*(n-1)
            sums[k]=g.add(sums[k],g.scale_by(g.mul(c,power),Q(factor)/t**k))
        c=g.scale_by(c,Q((2*n+1)**2,4*(n+1)**2))
        power=g.scale_by(power,t)
    u=1-t
    bounds=[1/u,N/u+t/u**2,N*N/u+2*N*t/u**2+t*(1+t)/u**3]
    # Exact upper power via outward interval recurrence rather than
    # constructing gigantic rational denominators near the cap.
    tails=[power[1]*v/t**k for k,v in enumerate(bounds)]
    return [g.box(a[0],a[1]+b) for a,b in zip(sums,tails)],tails


def periods(parameter,terms=128,bits=64):
    t,g=_params(parameter,terms,bits)
    A,at=_jets(g,t,terms)
    B,bt=_jets(g,1-t,terms)
    B[1]=g.neg(B[1])
    pi=_pi(g)
    def pf(U):
        return g.sub(g.add(g.scale_by(U[2],t*(1-t)),g.scale_by(U[1],1-2*t)),g.scale_by(U[0],Q(1,4)))
    residuals=[pf(A),pf(B)]
    W=g.sub(g.mul(A[0],B[1]),g.mul(A[1],B[0]))
    expected=g.div(g.box(-1),g.scale_by(pi,t*(1-t)))
    if any(not a<=0<=b for a,b in residuals) or max(W[0],expected[0])>min(W[1],expected[1]):
        raise ArithmeticError("Picard-Fuchs or Wronskian consistency failed")
    r=g.div(B[0],A[0])
    return {"schema":"legendre-picard-fuchs/v1","parameter":pack(t),"terms":terms,"bits":bits,
            "normalized_real_jets":[list(map(pack,x)) for x in A],
            "normalized_imaginary_jets":[list(map(pack,x)) for x in B],
            "real_period":list(map(pack,g.mul(pi,A[0]))),
            "imaginary_period_coefficient":list(map(pack,g.mul(pi,B[0]))),
            "period_ratio_imaginary":list(map(pack,r)),
            "tail_bounds":[list(map(pack,at)),list(map(pack,bt))],
            "ode_residuals":[list(map(pack,x)) for x in residuals],
            "connection":[[pack(0),pack(1)],[pack(1/(4*t*(1-t))),pack((2*t-1)/(t*(1-t)))]],
            "wronskian":list(map(pack,W)),"classical_wronskian":list(map(pack,expected)),
            "independent_solutions_certified":W[1]<0,
            "scope":"Legendre family on real 0<t<1, classical hypergeometric and period identities"}


def verify_periods(parameter,terms,bits,c):
    try:
        return _same(c,periods(parameter,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cusp(parameter,terms=128,bits=64):
    """At t=0, pi Im(tau)-log(16/t) lies in [-4t/(1-t),0].

    Classical logarithmic connection formula:
    pi F(1-t)=sum c_n t^n(log(16/t)-4(H_{2n}-H_n)).
    H_{2n}-H_n <=1 and c_n<=1, F(t)>=1.
    The bound is uniform as t tends to zero (not merely a sampled fit).
    """
    t,g=_params(parameter,terms,bits)
    P=periods(t,terms,bits)
    log=_log(g,16/t)
    pi=_pi(g)
    r=tuple(map(unpack,P["period_ratio_imaginary"]))
    diff=g.sub(g.mul(pi,r),log)
    bound=g.box(-4*t/(1-t),0)
    lo,hi=max(diff[0],bound[0]),min(diff[1],bound[1])
    if lo>hi:
        raise ArithmeticError("logarithmic cusp bound inconsistent")
    return {"schema":"legendre-logarithmic-cusp/v1","periods":P,
            "logarithmic_main_term":list(map(pack,log)),
            "uniform_error_interval":list(map(pack,bound)),
            "error_intersection":list(map(pack,(lo,hi))),
            "scope":"quantitative normalized period-ratio limit at t=0; not general limiting MHS"}


def verify_cusp(parameter,terms,bits,c):
    try:
        return _same(c,cusp(parameter,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
