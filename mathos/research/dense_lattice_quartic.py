"""Dense fixed-spacing scalar Wick-quartic lattice with nearest-neighbor precision."""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import rational,pack,unpack,Grid
from mathos.research.infinite_lattice_gaussian import green
from mathos.research.polynomial_forms import _same


def criterion(mu,stiffness,coupling,terms=16):
    u,k,l=map(rational,(mu,stiffness,coupling))
    if not Q(1,16)<=u<=64 or not Q(1,16)<=k<=64 or l<0:
        raise ValueError("positive bounded mass, stiffness and nonnegative coupling required")
    ref=green(u/k,[0,0],[0,0],terms)
    v=[unpack(x)/k for x in ref["covariance_interval"]]
    m=u/2
    q=4*k/(m+4*k)
    return {"schema":"dense-lattice-quartic-convexity/v1",
            "mass_squared":pack(u),"stiffness":pack(k),"coupling":pack(l),
            "fixed_infinite_reference_variance_interval":list(map(pack,v)),
            "walk_terms":terms,"uniform_coupling_cap":pack(u*u/24),
            "hessian_lower":pack(m),"conditional_curvature_lower":pack(m+4*k),
            "influence_row_upper":pack(q),"sufficient_condition_holds":l<=u*u/24,
            "volume_uniform":True,"fixed_lattice_spacing":True,
            "continuum_limit_certified":False}


def verify_criterion(mu,stiffness,coupling,terms,c):
    try:
        return _same(c,criterion(mu,stiffness,coupling,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def comparison(mu,stiffness,coupling,distance,degree=2,threshold=4,terms=16,bits=64):
    c=criterion(mu,stiffness,coupling,terms)
    if not c["sufficient_condition_holds"]:
        raise ValueError("convexity criterion failed")
    u,k,l=map(rational,(mu,stiffness,coupling))
    R=rational(threshold)
    if (type(distance) is not int or not 1<=distance<=10000 or type(degree) is not int
            or not 1<=degree<=32 or R<0 or type(bits) is not int or not 24<=bits<=128):
        raise ValueError("invalid distance, degree, threshold or precision")
    q=unpack(c["influence_row_upper"])
    M=max(Q(1),2/u)
    g=Grid(bits)
    return {"schema":"dense-lattice-quartic-comparison/v1","criterion":c,
            "distance":distance,"degree":degree,"threshold":pack(R),
            "boundary_w1_upper":pack(M*q**distance),
            "coordinate_covariance_upper":pack(2/u*q**distance),
            "absolute_moment_2degree_upper":pack(factorial(2*degree)*(2/u)**degree),
            "large_field_probability_upper":pack(min(Q(1),2*g.exp(g.box(-u*R*R/4))[1])),
            "free_exhaustion_limit":True,"arbitrary_boundary_uniform_certified":False,
            "scope":"zero Dirichlet exterior, fixed common infinite-reference Wick variance, zero external field"}


def verify_comparison(mu,stiffness,coupling,distance,degree,threshold,terms,bits,c):
    try:
        return _same(c,comparison(mu,stiffness,coupling,distance,degree,threshold,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def counterterm_scaling(mu,spacing,coupling,variance_lower):
    u,a,l,v=map(rational,(mu,spacing,coupling,variance_lower))
    if u<=0 or a<=0 or l<0 or v<0:
        raise ValueError("positive mass and spacing, nonnegative coupling and variance bound required")
    # For physical L2 lattice coordinates x=a phi in two dimensions,
    # the local quartic action is lambda/a^2 H4(x,a^2 v_phi).
    # At zero field the constant mode of a periodic precision has
    # Hessian mu-12 lambda v_phi, independent of a's explicit powers.
    return {"schema":"quartic-zero-field-scaling-diagnostic/v1",
            "spacing":pack(a),"squared_mass":pack(u),"coupling":pack(l),
            "point_variance_lower":pack(v),
            "zero_field_constant_mode_hessian_upper":pack(u-12*l*v),
            "uniform_global_convexity_excluded":12*l*v>=u,
            "nonexistence_inferred":False,
            "scope":"conditional on supplied point variance lower bound; periodic local Wick action, fixed bare mass"}


def verify_scaling(mu,spacing,coupling,variance_lower,c):
    try:
        return _same(c,counterterm_scaling(mu,spacing,coupling,variance_lower))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
