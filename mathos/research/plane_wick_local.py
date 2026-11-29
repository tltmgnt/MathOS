"""Localized continuum Wick interactions on R^2, with heat-time cutoffs.

Lebesgue measure, covariance integral exp(-mu*t) p_t dt.
A common Gaussian white noise on R^2 x (0,infinity) realizes
the full and spatially truncated heat kernels. The latter have
finite dependence range. All estimates refer to bounded supports.
"""
from fractions import Fraction as Q
from math import factorial,ceil
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _data(mu,area):
    u,S=map(rational,(mu,area))
    if not Q(1,16)<=u<=64 or not 1<=S<=64:
        raise ValueError("squared mass in [1/16,64], area budget in [1,64]")
    return u,S


def constants(mu,area,degree):
    u,S=_data(mu,area)
    if type(degree) is not int or not 1<=degree<=4:
        raise ValueError("degree 1..4 required")
    A=4+1/u
    D=4*S*factorial(degree)*degree*A**(degree-1)
    return A,D,max(Q(1),D)


def cutoff(mu,area,degree,level):
    A,D,C=constants(mu,area,degree)
    if type(level) is not int or not 0<=level<=4096:
        raise ValueError("level 0..4096 required")
    u,S=_data(mu,area)
    return {"schema":"plane-local-wick-heat-cutoff/v1","mass_squared":pack(u),
            "area_budget":pack(S),"degree":degree,"dyadic_level":level,
            "heat_cutoff":pack(Q(1,2**(8*level))),
            "covariance_ld_upper":pack(A),
            "point_variance_upper":pack(8*level+1/u),
            "local_chaos_difference_l2_squared_upper":pack(D*Q(1,4)**level),
            "local_chaos_difference_l2_upper":pack(C*Q(1,2)**level),
            "translation_uniform":True,"spatial_kernel_truncation_uniform":True,
            "scope":"local test |f|<=1, support measure <=area; infinite-plane free reference"}


def verify_cutoff(mu,area,degree,level,c):
    try:
        return _same(c,cutoff(mu,area,degree,level))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def threshold(mu,area,k):
    u,S=_data(mu,area)
    if type(k) is not int or k<0:
        raise ValueError("nonnegative level required")
    return 12*S*(8*k+1/u)**2


def integrability(mu,area,exponent):
    u,S=_data(mu,area)
    l=rational(exponent)
    if not 0<=l<=32:
        raise ValueError("exponent in [0,32] required")
    _,_,C=constants(u,S,4)
    K=16
    # k^6*2^-k decreases for k>=16.
    while 8*C*K**6*Q(1,2)**K>Q(1,2):
        K*=2
        if K>4096:
            raise ArithmeticError("tail search cap exceeded")
    K=max(K,ceil(24*S*l*(16+1/u)**2))
    U=threshold(u,S,K)
    return {"schema":"plane-local-nelson/v1","area_budget":pack(S),
            "mass_squared":pack(u),"exponent_parameter":pack(l),
            "initial_tail_level":K,"negative_tail_threshold":pack(U),
            "exponent":pack(l*U),"partition_lower":pack(1),
            "moment_upper_rule":"exp(exponent)+1",
            "tail_rule":"P(V < -U_k)<=2^(-2*k^3) for k>=K",
            "uniform_in_location_and_heat_cutoff":True,
            "scope":"nonnegative local test f<=1; Gaussian reference, not arbitrary interacting exterior"}


def verify_integrability(mu,area,exponent,c):
    try:
        return _same(c,integrability(mu,area,exponent))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
