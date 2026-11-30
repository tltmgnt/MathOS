"""One-site elimination in a two-site strongly convex quartic action."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def eliminate(diagonal,neighbor_diagonal,bond,coupling,variance,field):
    A,D,b,l,v,x=map(rational,(diagonal,neighbor_diagonal,bond,coupling,variance,field))
    if min(A,D,v)<=0 or min(b,l)<0 or A*D<=b*b:
        raise ValueError("positive precision and variance, nonnegative bond and coupling required")
    a,d=A-12*l*v,D-12*l*v
    if a<=0 or d<=0 or a*d<=b*b:
        raise ValueError("strict uniform block convexity required")
    h=b*x
    correction=h*h/(2*d)
    # Effective action relative to x=0. Integrate y with normalized
    # even density proportional to exp(-D*y^2/2-l*H4(y,v)).
    base=A*x*x/2+l*(x**4-6*v*x*x)
    return {"schema":"quartic-one-site-block-flow/v1",
            "field":pack(x),"conditional_curvature_lower":pack(d),
            "effective_curvature_lower":pack(a-b*b/d),
            "effective_curvature_upper_at_field":pack(A+12*l*x*x-12*l*v),
            "log_mgf_interval":list(map(pack,(0,correction))),
            "effective_action_relative_interval":list(map(pack,(base-correction,base))),
            "induced_quadratic_correction_upper":pack(b*b/d),
            "exact_elimination_preserves_convexity":True,
            "quartic_family_closed_under_elimination":False,
            "scope":"one exact marginalization, bounds on nonpolynomial effective potential; no iterated RG trajectory"}


def verify_eliminate(diagonal,neighbor_diagonal,bond,coupling,variance,field,c):
    try:
        return _same(c,eliminate(diagonal,neighbor_diagonal,bond,coupling,variance,field))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
