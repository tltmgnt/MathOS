"""Long-range tree bounds for bounded smeared cosine interactions.

Tilt the massive plane Gaussian by exp(lambda integral cos(Y_x) dx),
Y_x the unit-square smeared field. This is not local Wick Phi^4_2
or the unsmeared sine-Gordon model. BKAR forest formula is a dependency.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.multiscale_heat_covariance import mass,constants,localization
from mathos.research.polynomial_forms import _same


def criterion(mu,coupling):
    u=mass(mu)
    l=rational(coupling)
    if l<0:
        raise ValueError("nonnegative coupling required")
    alpha,B=constants(u)
    q=3*l*B
    ok=q<=Q(1,2)
    return {"schema":"smeared-cosine-tree-criterion/v1","mass_squared":pack(u),
            "coupling":pack(l),"weighted_covariance_l1_and_sup_upper":pack(B),
            "weighted_decay_exponent":pack(alpha),"tree_series_ratio":pack(q),
            "uniform_coupling_cap":pack(1/(6*B)),
            "sufficient_condition_holds":ok,"uniform_in_localization_and_heat_cutoffs":True,
            "quartic_interaction_certified":False,
            "scope":"bounded cosine of unit-square smeared Gaussian field; classical positive Gaussian forest interpolation"}


def verify_criterion(mu,coupling,c):
    try:
        return _same(c,criterion(mu,coupling))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _data(mu,coupling):
    c=criterion(mu,coupling)
    if not c["sufficient_condition_holds"]:
        raise ValueError("weak cosine coupling condition failed")
    return c,*(unpack(c[k]) for k in ("weighted_covariance_l1_and_sup_upper","weighted_decay_exponent","tree_series_ratio"))


def correlations(mu,coupling,distance,order=8,bits=64):
    c,B,a,q=_data(mu,coupling)
    d=rational(distance)
    if not 0<=d<=1000000 or type(order) is not int or not 1<=order<=10000 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("nonnegative bounded distance, order 1..10000 and valid precision required")
    g=Grid(bits)
    decay=g.exp(g.box(-a*d))[1]
    # n interaction vertices, one root: coefficient <=3 q^n.
    # two roots: <=9 B q^n, using a sup bound for one path edge.
    return {"schema":"smeared-cosine-long-range-clusters/v1","criterion":c,
            "distance_l1":pack(d),"retained_interaction_order":order,
            "one_root_series_tail_upper":pack(3*q**(order+1)/(1-q)),
            "two_root_series_tail_upper":pack(9*B*q**(order+1)/(1-q)*decay),
            "exterior_deletion_expectation_error_upper":pack(min(Q(2),3*q/(1-q)*decay)),
            "two_exhaustion_expectation_error_upper":pack(min(Q(2),6*q/(1-q)*decay)),
            "connected_vertex_observable_upper":pack(min(Q(2),9*B/(1-q)*decay)),
            "absolute_pressure_upper":pack(3*rational(coupling)/(1-q)),
            "full_covariance_local_thermodynamic_limit":True,
            "reflection_positive_hamiltonian_certified":False,
            "scope":"vertex observables exp(i s Y_x), |s|<=1; spatial l1 distance, bounded perturbation"}


def verify_correlations(mu,coupling,distance,order,bits,c):
    try:
        return _same(c,correlations(mu,coupling,distance,order,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def removal(mu,coupling,radius,bits=64):
    c,B,a,q=_data(mu,coupling)
    loc=localization(mu,radius,bits)
    delta=unpack(loc["unweighted_covariance_l1_and_smeared_sup_error_upper"])
    # For n interaction vertices + root, a telescoping tree edge
    # replacement costs n delta/B. The Gaussian factor difference
    # costs (n+1)^2 delta/2. Sum with majorant 3 q^n.
    s0=1/(1-q)
    s1=q/(1-q)**2
    s2=q*(1+q)/(1-q)**3
    root=3*delta*(s1/B+(s2+2*s1+s0)/2)
    # Pressure term with n>=1 vertices: 3 lambda q^(n-1)
    # and difference <=(n-1)delta/B + n^2 delta/2.
    pressure=3*rational(coupling)*delta*(s1/B+(s2+2*s1+s0)/2)
    return {"schema":"smeared-cosine-localization-removal/v1","criterion":c,
            "localization":loc,"uniform_vertex_expectation_error_upper":pack(min(Q(2),root)),
            "uniform_pressure_error_upper":pack(pressure),
            "fixed_positive_coupling_allowed":True,
            "scope":"uniform over interaction volumes; same smeared cosine action, not quartic localization removal"}


def verify_removal(mu,coupling,radius,bits,c):
    try:
        return _same(c,removal(mu,coupling,radius,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
