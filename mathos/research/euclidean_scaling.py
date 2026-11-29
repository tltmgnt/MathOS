"""Quantitative scaling limits in free Euclidean time and 2D Z2 area models.

Rational Euler rates approximate exponential correlations with explicit
error. Continuous Gaussian covariance yields consistent finite-dimensional
distributions, and the Hermite basis of its OU semigroup gives a gap.
This is not interacting four-dimensional gauge reconstruction.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same
from mathos.research.euclidean_gaussian import _times,_wick


def _params(m,h):
    m,h=map(rational,(m,h))
    if m<=0 or h<=0 or m*h>=1:
        raise ValueError("positive mass and step with mass*step<1 required")
    return m,h,1-m*h


def _pairings(n):
    out=1
    for j in range(1,n,2):
        out*=j
    return out if n%2==0 else 0


def _exp_interval(x,bits):
    if type(bits) is not int or not 1<=bits<=256:
        raise ValueError("precision 1..256 required")
    g=Grid(bits)
    return g.exp(g.box(x))


def gaussian_limit(mass,step,times,bits=48):
    """Times are fixed rational physical times on the supplied lattice.
    The moment error uses |(1-mh)^n-exp(-mhn)|<=n(mh)^2/2,
    and telescoping products of covariances bounded by one.
    """
    m,h,r=_params(mass,step)
    if type(bits) is not int or not 1<=bits<=256:
        raise ValueError("precision 1..256 required")
    if type(times) is not list or len(times)>20:
        raise ValueError("at most twenty rational times required")
    ts=list(map(rational,times))
    indices=[t/h for t in ts]
    if any(x.denominator!=1 for x in indices):
        raise ValueError("physical times must lie on time grid")
    idx=[int(x) for x in indices]
    diameter=max(ts)-min(ts) if ts else Fraction(0)
    err=Fraction(len(ts),2)*_pairings(len(ts))*diameter*m*m*h/2
    exact=_wick(_times(idx),r)
    # Interval for the true continuum Wick moment, using exact lattice
    # moment plus the analytic error; nonnegative for these monomials.
    lo,hi=max(Fraction(0),exact-err),exact+err
    cov=[]
    for t in ts:
        cov.append([[pack(x) for x in _exp_interval(-m*abs(t-s),bits)] for s in ts])
    return {"schema":"free-euclidean-time-limit/v1","mass":pack(m),"step":pack(h),
            "times":list(map(pack,ts)),"rate":pack(r),"lattice_moment":pack(exact),
            "moment_error_upper":pack(err),"continuum_moment_interval":[pack(lo),pack(hi)],
            "continuum_covariance_intervals":cov,"bits":bits,
            "gap_interval":[pack(m),pack(m/(1-m*h))],
            "continuum_gap":pack(m),
            "scope":"stationary scalar OU field, 0+1 dimensions"}


def verify_gaussian(mass,step,times,bits,c):
    try:
        return _same(c,gaussian_limit(mass,step,times,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def area_limit(tension,cell_area,cells,bits=48):
    """Exact Z2 Wilson expectation at fixed total physical area.
    Product rate 1-sigma*a is compared to exp(-sigma*A).
    This is a planar area-law scaling model, not a mass-gap result.
    """
    s,a,r=_params(tension,cell_area)
    if type(cells) is not int or cells<0:
        raise ValueError("nonnegative cell count required")
    A=a*cells
    w=r**cells
    err=cells*(s*a)**2/2
    lo,hi=_exp_interval(-s*A,bits)
    if w>hi or w+err<lo:
        raise ArithmeticError("area-law enclosure inconsistency")
    return {"schema":"planar-z2-area-scaling/v1","tension":pack(s),"cell_area":pack(a),
            "cells":cells,"physical_area":pack(A),"rate":pack(r),"wilson_expectation":pack(w),
            "continuum_exponential_interval":[pack(lo),pack(hi)],
            "error_upper":pack(err),"bits":bits,
            "scope":"planar independent plaquette area law; no physical mass gap inferred"}


def verify_area(tension,cell_area,cells,bits,c):
    try:
        return _same(c,area_limit(tension,cell_area,cells,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def hermite_spectrum(mass,step,degree):
    """The stationary OU transfer operator has normalized Hermite
    eigenfunctions, with eigenvalues r^n (discrete) or exp(-mtn)
    (continuous). Record finitely many modes and symbolic tail.
    """
    m,h,r=_params(mass,step)
    if type(degree) is not int or not 0<=degree<=10000:
        raise ValueError("degree 0..10000 required")
    return {"schema":"ou-hermite-spectrum/v1","mass":pack(m),"step":pack(h),
            "rate":pack(r),"modes":[{"degree":n,"transfer_eigenvalue":pack(r**n),
                                    "continuum_energy":pack(m*n)} for n in range(degree+1)],
            "omitted_transfer_norm":pack(r**(degree+1)),
            "discrete_gap_interval":[pack(m),pack(m/r)],
            "continuum_gap":pack(m),
            "scope":"free scalar Gaussian Markov semigroup"}


def verify_hermite(mass,step,degree,c):
    try:
        return _same(c,hermite_spectrum(mass,step,degree))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
