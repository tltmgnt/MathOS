"""Weighted cluster consequences for the finite-range continuum model.

Bounds concern free perturbation exhaustions, or changes of weak
couplings away from the observation, not arbitrary conditioned
exterior field values. Distances are in the dependency graph.
"""
from fractions import Fraction as Q
from math import ceil
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import continuum_polymer_bounds as pb
from mathos.research.polynomial_forms import _same


def _data(mu,R,l):
    c=pb.criterion(mu,R,l)
    if not c["sufficient_condition_holds"]:
        raise ValueError("weak coupling condition failed")
    return c,unpack(c["weighted_anchored_polymer_sum_upper"]),unpack(c["bounded_source_radius"])


def local(mu,radius,coupling,distance,degree=0,test_l2_budget=1):
    c,S,z=_data(mu,radius,coupling)
    if type(distance) is not int or not 1<=distance<=100000:
        raise ValueError("positive graph distance <=100000 required")
    H=Q(1)
    if degree:
        src=pb.polynomial_source(mu,radius,coupling,degree,test_l2_budget)
        z=unpack(src["source_radius"])
        H=unpack(src["polynomial_l2p_upper"])
    elif type(degree) is not int:
        raise ValueError("integer degree required")
    # Cauchy derivative of log partition, clusters containing source.
    # e^-d <= 2^-d. Two exhaustions cost a factor two.
    tail=Q(1,2**distance)
    err=2*S/z*tail
    corr=S/(z*z)*tail
    if not degree:
        err=min(Q(2),err)
        corr=min(Q(2),corr)
    return {"schema":"localized-continuum-thermodynamic-local/v1",
            "criterion":c,"graph_distance":distance,"degree":degree,
            "source_radius":pack(z),"local_moment_absolute_upper":pack(S/z),
            "boundary_expectation_difference_upper":pack(err),
            "connected_correlation_upper":pack(corr),
            "single_cell_marginal_tv_upper":None if degree else pack(min(Q(1),err/2)),
            "physical_spatial_decay_rate_lower":pack(Q(1,c["dependency_jump"])),
            "fixed_radius_exhaustion_limit":True,
            "arbitrary_exterior_conditioning_certified":False,
            "reflection_positive_hamiltonian_certified":False,
            "scope":"single-cell bounded measurable tests or products of smeared fields in one cell; covariance between distinct cells"}


def verify_local(mu,radius,coupling,distance,degree,test_l2_budget,c):
    try:
        return _same(c,local(mu,radius,coupling,distance,degree,test_l2_budget))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def pressure(mu,radius,coupling,side):
    c,S,z=_data(mu,radius,coupling)
    if type(side) is not int or not 1<=side<=100000:
        raise ValueError("positive square side <=100000 required")
    jump=c["dependency_jump"]
    # Assign every translation-invariant cluster a weight divided by
    # the number of distinct occupied vertices, rooted at each vertex.
    # Root tail for diameter >=d has exp(-ceil(d/jump)).
    # For distance j from boundary, missing root weight <=S exp(-ceil(j/jump)).
    # At most 4*side vertices per boundary layer.
    error=min(2*S,8*jump*S/side)
    return {"schema":"localized-continuum-pressure-limit/v1",
            "criterion":c,"side":side,"pressure_absolute_upper":pack(S),
            "boundary_pressure_error_upper":pack(error),
            "translation_invariant_cell_couplings_required":True,
            "pressure_limit_exists":True,
            "scope":"normalized log partition per unit cell for identical translated interactions, fixed localization radius"}


def verify_pressure(mu,radius,coupling,side,c):
    try:
        return _same(c,pressure(mu,radius,coupling,side))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cutoff_stability(mu,radius,coupling,volume,level):
    c,S,z=_data(mu,radius,coupling)
    if type(volume) is not int or not 1<=volume<=100000 or type(level) is not int or not 0<=level<=4096:
        raise ValueError("finite cell count 1..100000 and level 0..4096 required")
    u=rational(mu)
    l=rational(coupling)
    p=c["color_count"]
    _,_,C=pb.wl.constants(u,1,4)
    # Uniform single-site Lp activity error from hypercontractivity
    # and Holder; both cutoff weights have L2p norm <=4.
    delta=8*l*(2*p-1)**2*C*Q(1,2**level)
    # Telescoping products by coloring and Holder.
    # Each W has Lp norm <=1+eta. Z>=1 by Jensen.
    eta=unpack(c["unmarked_activity_norm_upper"])
    # A finite-volume bound, with symbolic volume factor to avoid
    # giant powers. No simultaneous-limit claim from this alone.
    return {"schema":"localized-continuum-finite-volume-cutoff/v1",
            "criterion":c,"volume":volume,"dyadic_level":level,
            "single_activity_lp_error_upper":pack(delta),
            "density_tv_prefactor":pack(volume*delta),
            "volume_factor_base":pack(1+eta),"volume_factor_exponent":volume-1,
            "tv_bound_rule":"min(1,prefactor * base^exponent)",
            "uniform_local_joint_limit_via_cluster_dominated_convergence":True,
            "scope":"finite volume TV bound on common noise; local joint limit uses cluster theorem, not this volume-dependent bound"}


def verify_cutoff_stability(mu,radius,coupling,volume,level,c):
    try:
        return _same(c,cutoff_stability(mu,radius,coupling,volume,level))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
