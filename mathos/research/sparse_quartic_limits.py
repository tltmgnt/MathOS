"""Wasserstein comparison for the sparse smeared Wick-quartic array.

Uses the one-dimensional conditional strong convexity comparison,
weighted Dobrushin bounds and Brascamp-Lieb. No arbitrary exterior
values or continuum local Phi4 limit are certified.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack,Grid
from mathos.research.sparse_quartic_stability import _data,V0
from mathos.research.multiscale_heat_covariance import constants
from mathos.research.polynomial_forms import _same


def boundary(mu,coupling,distance,spacing=None,bits=64):
    u,l,c=_data(mu,coupling,spacing)
    d=rational(distance)
    if d<0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("nonnegative physical l1 distance and valid precision required")
    g=Grid(bits)
    M=max(Q(1),2/u)
    a=unpack(c["weighted_exponent"])
    err=min(2*M,4*M*g.exp(g.box(-a*d))[1])
    return {"schema":"sparse-quartic-boundary-wasserstein/v1",
            "criterion":c,"distance_l1":pack(d),
            "one_site_wasserstein_error_upper":pack(err),
            "first_absolute_moment_upper":pack(M),
            "finite_dimensional_exhaustion_limit":True,
            "arbitrary_conditioned_boundary_certified":False,
            "scope":"compare deletion/change of weak quartic tilts on a common Gaussian marginal; W1 coordinate coupling"}


def verify_boundary(mu,coupling,distance,spacing,bits,c):
    try:
        return _same(c,boundary(mu,coupling,distance,spacing,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _comparison(u,l,c,delta):
    M=max(Q(1),2/u)
    # Inverse identity; each precision row norm <=2/V0.
    precision=4*delta/V0**2
    conditional=2*M*(precision+12*l*delta)/u
    err=min(2*M,2*conditional)
    return {"covariance_row_difference_upper":pack(delta),
            "precision_row_difference_upper":pack(precision),
            "one_site_wasserstein_error_upper":pack(err)}


def removal(mu,coupling,radius,spacing=None,bits=64):
    u,l,c=_data(mu,coupling,spacing)
    R=rational(radius)
    if R<1 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("radius >=1 and valid precision required")
    g=Grid(bits)
    rho=min(Q(1),u)/2
    # min(delta0, B exp(-alpha*d)) <= sqrt(delta0 B) exp(-alpha*d/2).
    # delta0<=4/u exp(-rho R), B=16/u, sum over grid <=9.
    delta=72/u*g.exp(g.box(-rho*R/2))[1]
    return {"schema":"sparse-quartic-localization-removal/v1","criterion":c,
            "radius":pack(R),**_comparison(u,l,c,delta),
            "fixed_positive_coupling_allowed":True,
            "smearing_and_spacing_held_fixed":True,
            "scope":"uniform over finite sparse arrays and their exhaustion limits"}


def verify_removal(mu,coupling,radius,spacing,bits,c):
    try:
        return _same(c,removal(mu,coupling,radius,spacing,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def ultraviolet(mu,coupling,level,spacing=None):
    u,l,c=_data(mu,coupling,spacing)
    if type(level) is not int or not 4<=level<=4096:
        raise ValueError("level 4..4096 required")
    _,B=constants(u)
    # Heat cutoff epsilon=2^(-2k). Smear covariance sup error <=epsilon.
    delta=9*max(Q(1),B)*Q(1,2)**level
    return {"schema":"sparse-quartic-heat-cutoff-removal/v1","criterion":c,
            "level":level,"heat_cutoff":pack(Q(1,2**(2*level))),
            **_comparison(u,l,c,delta),
            "uniform_in_volume_and_localization":True,
            "scope":"actual smeared covariance and variance-dependent Wick subtraction; not unsmeared counterterm removal"}


def verify_ultraviolet(mu,coupling,level,spacing,c):
    try:
        return _same(c,ultraviolet(mu,coupling,level,spacing))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def linear_response(mu,coupling,distance,spacing=None,bits=64):
    u,l,c=_data(mu,coupling,spacing)
    d=rational(distance)
    if d<0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("nonnegative distance and valid precision required")
    g=Grid(bits)
    a=unpack(c["weighted_exponent"])
    bound=4/u*g.exp(g.box(-a*d))[1]
    return {"schema":"sparse-quartic-linear-response/v1","criterion":c,
            "distance_l1":pack(d),"coordinate_covariance_absolute_upper":pack(bound),
            "lipschitz_observable_linear_response_upper":pack(bound),
            "scope":"one 1-Lipschitz coordinate observable and one linear coordinate insertion; no Hamiltonian reconstruction"}


def verify_linear_response(mu,coupling,distance,spacing,bits,c):
    try:
        return _same(c,linear_response(mu,coupling,distance,spacing,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
