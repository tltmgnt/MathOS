"""Finite-volume Phi^4_2 Gibbs limit with explicit Nelson tail arithmetic.

All certificates refer to a fixed two-torus and positive squared mass.
Huge exponential bounds are represented by their rational exponent.
"""
from fractions import Fraction as Q
from math import ceil
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research.torus_gaussian_field import mass
from mathos.research.torus_wick_chaos import constants


def _threshold(u,k):
    return 12*(1/u+14+8*k)**2


def integrability(mu,coupling):
    u=mass(mu)
    l=rational(coupling)
    if not 0<=l<=16:
        raise ValueError("coupling in [0,16] required")
    _,_,C=constants(u,4)
    K=80
    # For k>=80, k^6 (11/12)^k is decreasing.
    while 8*C*K**6*Q(11,12)**K>Q(1,2):
        K*=2
        if K>16384:
            raise ArithmeticError("tail search cap exceeded")
    # lambda U_(k+1) <= k^3/2 for all k>=K.
    K=max(K,ceil(24*l*(1/u+22)**2),1)
    U=_threshold(u,K)
    return {"schema":"wick-quartic-nelson-tail/v1","mass_squared":pack(u),
            "exponent_parameter":pack(l),"initial_tail_level":K,
            "negative_tail_threshold":pack(U),
            "negative_tail_rule":"P(V_N < -U_k) <= 2^(-2*k^3) for k >= K",
            "exponential_moment_upper":"exp(exponent)+1",
            "exponent":pack(l*U),"partition_lower":pack(1),
            "uniform_over_square_and_spatial_cutoffs":True,
            "scope":"finite-volume scalar Wick quartic; Gaussian hypercontractivity dependency"}


def verify_integrability(mu,coupling,c):
    try:
        return _same(c,integrability(mu,coupling))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def gibbs_limit(mu,coupling,tolerance):
    u=mass(mu)
    l,e=map(rational,(coupling,tolerance))
    if not 0<=l<=8 or not 0<e<1:
        raise ValueError("coupling in [0,8] and tolerance in (0,1) required")
    from mathos.research.analytic_intervals import unpack
    I=integrability(u,2*l)
    _,_,C=constants(u,4)
    # TV <= 4 lambda C exp(lambda U_K-k/12).
    # exp(-a)<=1/(1+a), so a >= 4 lambda C/e suffices.
    E=unpack(I["exponent"])/2
    k=ceil(12*(E+4*l*C/e)) if l else 0
    return {"schema":"phi4-two-torus-gibbs-limit/v1","coupling":pack(l),
            "tv_tolerance":pack(e),"sufficient_dyadic_level":k,
            "cutoff_rule":"N >= 2^sufficient_dyadic_level",
            "uniform_weight_l2_certificate":I,
            "partition_lower":pack(1),"finite_volume_gibbs_limit":True,
            "reflection_positive_via_spatial_cutoff":True,
            "sharp_time_fourier_cutoff_reflection_certified":False,
            "infinite_volume_or_gauge_mass_gap_certified":False}


def verify_limit(mu,coupling,tolerance,c):
    try:
        return _same(c,gibbs_limit(mu,coupling,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
