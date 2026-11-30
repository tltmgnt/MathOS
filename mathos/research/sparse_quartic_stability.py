"""Uniform precision/convexity bounds for sparse smeared plane Wick quartics.

Smears are unit-square averages centered at L Z^2, not point fields.
All finite-volume reference matrices are Gaussian marginals, with
optional heat cutoff <=1/256 and spatial kernel radius >=1.
"""
from fractions import Fraction as Q
from math import ceil, factorial
from mathos.research.analytic_intervals import rational,pack,unpack,Grid
from mathos.research.multiscale_heat_covariance import mass,constants
from mathos.research.polynomial_forms import _same

V0=Q(1,8192)


def criterion(mu,coupling,spacing=None):
    u=mass(mu)
    l=rational(coupling)
    if l<0:
        raise ValueError("nonnegative quartic coupling required")
    alpha,B=constants(u)
    a=alpha/2
    k=1
    while B*4*Q(1,2)**k/(1-Q(1,2)**k)**2>V0/8:
        k+=1
    minimum=ceil(k/a)
    L=minimum if spacing is None else spacing
    if type(L) is not int or not minimum<=L<=1000000:
        raise ValueError("integer spacing at least the certified minimum required")
    z=Q(1,2)**k
    row=B*4*z/(1-z)**2
    cap=u*u/48
    return {"schema":"sparse-smeared-quartic-stability/v1",
            "mass_squared":pack(u),"coupling":pack(l),"spacing":L,
            "minimum_spacing":minimum,"variance_lower":pack(V0),
            "variance_upper":pack(1/u),"weighted_exponent":pack(a),
            "weighted_offdiagonal_covariance_row_upper":pack(row),
            "relative_covariance_row_upper":pack(Q(1,8)),
            "relative_precision_remainder_upper":pack(Q(1,7)),
            "uniform_coupling_cap":pack(cap),
            "hessian_lower":pack(u/2),"conditional_influence_row_upper":pack(Q(2,7)),
            "sufficient_condition_holds":l<=cap,
            "uniform_in_volume_and_radius":True,
            "local_unsmeared_phi4_certified":False,
            "scope":"sparse unit-square averages of a continuum plane Gaussian; quartic on fixed array, not local continuum interaction"}


def verify_criterion(mu,coupling,spacing,c):
    try:
        return _same(c,criterion(mu,coupling,spacing))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _data(mu,coupling,spacing):
    c=criterion(mu,coupling,spacing)
    if not c["sufficient_condition_holds"]:
        raise ValueError("uniform convexity criterion failed")
    return mass(mu),rational(coupling),c


def moments(mu,coupling,degree,radius,spacing=None,bits=64):
    u,l,c=_data(mu,coupling,spacing)
    R=rational(radius)
    if type(degree) is not int or not 1<=degree<=32 or R<0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("degree 1..32, nonnegative threshold and valid precision required")
    g=Grid(bits)
    # Centered sub-Gaussian by strong log concavity and global sign symmetry.
    even=factorial(2*degree)*Q(2,u)**degree
    tail=min(Q(1),2*g.exp(g.box(-u*R*R/4))[1])
    return {"schema":"sparse-quartic-large-field/v1","criterion":c,
            "degree":degree,"threshold":pack(R),
            "absolute_moment_2degree_upper":pack(even),
            "large_field_probability_upper":pack(tail),
            "variance_upper":pack(2/u),
            "partition_log_per_site_interval":list(map(pack,(0,6*l/u**2))),
            "scope":"zero external field, any finite subset and site couplings within cap; uniform sub-Gaussian moments"}


def verify_moments(mu,coupling,degree,radius,spacing,bits,c):
    try:
        return _same(c,moments(mu,coupling,degree,radius,spacing,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
