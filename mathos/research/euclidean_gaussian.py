"""Stationary Gaussian Euclidean time field with covariance r^|i-j|.

Variance one; scalar Gaussian Markov chain on integer times. Exact
Wick moments and reflected polynomial Gram matrices. The continuous
OU analogue is a 0+1-dimensional free field, not a gauge QFT.
"""
from fractions import Fraction
from functools import lru_cache
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc
from mathos.research.operator_states import _psd


def _rate(rate):
    r=rational(rate)
    if not 0<r<1:
        raise ValueError("strict correlation rate between zero and one required")
    return r


def _times(times):
    if type(times) is not list or any(type(t) is not int for t in times):
        raise ValueError("integer time list required")
    if len(times)>20:
        raise ValueError("at most twenty insertions per moment")
    return tuple(times)


def _wick(times,r):
    @lru_cache(None)
    def go(ts):
        if not ts:
            return Fraction(1)
        if len(ts)%2:
            return Fraction(0)
        return sum((r**abs(ts[0]-ts[j])*go(ts[1:j]+ts[j+1:])
                    for j in range(1,len(ts))),Fraction(0))
    return go(tuple(sorted(times)))


def moment(rate,times):
    r,ts=_rate(rate),_times(times)
    return {"schema":"gaussian-wick-moment/v1","rate":pack(r),
            "times":list(ts),"moment":pack(_wick(ts,r))}


def verify_moment(rate,times,c):
    try:
        return _same(c,moment(rate,times))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def covariance(rate,times):
    r,ts=_rate(rate),_times(times)
    G=rc.matrix(len(ts),len(ts),[[r**abs(t-s) for s in ts] for t in ts])
    # Repeated times legitimately give a singular covariance.
    return {"schema":"gaussian-time-covariance/v1","rate":pack(r),"times":list(ts),
            "covariance":rc._packed(G),"psd":_psd(G)}


def verify_covariance(rate,times,c):
    try:
        return _same(c,covariance(rate,times))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def reflection(rate,monomials):
    """K_ij=E[(theta M_i) M_j] for positive-time monomials.
    Every real polynomial in their span has nonnegative reflected
    quadratic form. Conditional independence given X_0 proves this
    generally for the stationary Gaussian Markov model.
    """
    r=_rate(rate)
    if type(monomials) is not list:
        raise ValueError("monomial list required")
    ms=[_times(t) for t in monomials]
    if any(len(t)>10 or any(x<0 for x in t) for t in ms):
        raise ValueError("nonnegative times, degree at most ten required")
    G=rc.matrix(len(ms),len(ms),[[_wick(tuple(-x for x in a)+b,r) for b in ms] for a in ms])
    R,pivots,_=rc._reduce(G)
    return {"schema":"gaussian-polynomial-reflection/v1","rate":pack(r),
            "monomials":[list(t) for t in ms],"gram":rc._packed(G),
            "psd":_psd(G),"quotient_dimension":len(pivots),
            "nullspace":rc._packed(rc._kernel(R,pivots))}


def verify_reflection(rate,monomials,c):
    try:
        return _same(c,reflection(rate,monomials))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def decimate(rate,stride,times):
    """Restriction to every stride-th time is the same Gaussian
    model with correlation rate r^stride (all moments, not only
    two-point functions, by Gaussianity).
    """
    r,ts=_rate(rate),_times(times)
    if type(stride) is not int or stride<1:
        raise ValueError("positive integer stride required")
    q=r**stride
    original=_wick(tuple(stride*t for t in ts),r)
    coarse=_wick(ts,q)
    if original!=coarse:
        raise ArithmeticError("Gaussian decimation mismatch")
    return {"schema":"gaussian-exact-decimation/v1","rate":pack(r),
            "stride":stride,"coarse_rate":pack(q),"times":list(ts),
            "moment":pack(coarse)}


def verify_decimation(rate,stride,times,c):
    try:
        return _same(c,decimate(rate,stride,times))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
