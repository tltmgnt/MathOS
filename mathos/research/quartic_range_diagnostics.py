"""Explicit obstruction of the previous sufficient quartic KP criterion.

The upper bound on its sufficient coupling cap goes to zero; failure
of this particular sufficient test is NOT a nonexistence theorem.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.multiscale_heat_covariance import mass
from mathos.research.continuum_polymer_bounds import criterion
from mathos.research.polynomial_forms import _same


def diagnostic(mu,radius,coupling):
    u=mass(mu)
    l=rational(coupling)
    if l<=0 or type(radius) is not int or not 1<=radius<=1000000:
        raise ValueError("positive fixed coupling and integer radius 1..1000000 required")
    p=(2*radius+2)**2
    D=(4*radius+3)**2-1
    Vp=(2*p-1)**2*24*(4+1/u)**4
    upper=1/(288*(D+1)**2*Vp)
    coarse=Q(1,288*256*16*24)/radius**8/(4+1/u)**4
    if upper>coarse:
        raise ArithmeticError("range decay bound failed")
    actual=unpack(criterion(u,radius,l)["uniform_coupling_cap"]) if radius<=4 else None
    return {"schema":"quartic-localization-criterion-diagnostic/v1","radius":radius,
            "coupling":pack(l),"cap_upper":pack(upper),"inverse_eighth_power_upper":pack(coarse),
            "actual_previous_cap":None if actual is None else pack(actual),
            "previous_sufficient_test_impossible":l>upper,
            "fixed_coupling_uniformity_established":False,
            "nonexistence_inferred":False,
            "scope":"diagnostic of the prior degree/color-count sufficient criterion only"}


def verify_diagnostic(mu,radius,coupling,c):
    try:
        return _same(c,diagnostic(mu,radius,coupling))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
