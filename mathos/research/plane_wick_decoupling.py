"""Two separated localized Wick Gibbs perturbations of the plane GFF.

Compare to the same Gaussian white noise with heat kernels truncated
in spatial radius R. Disjoint R-neighborhoods are independent.
This is not a many-body cluster expansion at fixed positive density.
"""
from fractions import Fraction as Q
from math import factorial,ceil
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import plane_wick_local as wl
from mathos.research.polynomial_forms import _same


def kernel(mu,area,degree,radius):
    u,S=wl._data(mu,area)
    A,_,_=wl.constants(u,S,degree)
    R=rational(radius)
    if R<1:
        raise ValueError("radius at least one required")
    rho=min(Q(1),u)/2
    # Difference of full and cross/truncated covariances in L^degree
    # <= B exp(-rho R); point variance of omitted field <=6/mu exp(-rho R).
    B=4*(4+2/u)
    D=2*S*factorial(degree)*degree*A**(degree-1)*B
    C=max(Q(1),D)
    F=max(Q(1),6/u)
    return {"schema":"plane-heat-kernel-localization/v1",
            "radius":pack(R),"decay_rate":pack(rho/2),
            "covariance_ld_prefactor":pack(B),
            "chaos_l2_prefactor":pack(C),"smeared_field_l2_prefactor":pack(F),
            "norm_error_rule":"prefactor * exp(-decay_rate * radius)",
            "smeared_test_l1_upper":pack(1),
            "independent_if_support_distance_gt_twice_radius":True}


def verify_kernel(mu,area,degree,radius,c):
    try:
        return _same(c,kernel(mu,area,degree,radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def separation(mu,area,coupling,tolerance):
    u,S=wl._data(mu,area)
    l,e=map(rational,(coupling,tolerance))
    if S>32 or not 0<=l<=8 or not 0<e<1:
        raise ValueError("per-block area <=32, coupling in [0,8], tolerance in (0,1)")
    K=kernel(u,2*S,4,1)
    C,F,rate=map(unpack,(K["chaos_l2_prefactor"],K["smeared_field_l2_prefactor"],K["decay_rate"]))
    I=wl.integrability(u,2*S,2*l)
    E=unpack(I["exponent"])/2
    # Each normalized expectation changes by <= P exp(E-rate R)
    # for a bounded 1-Lipschitz scalar smeared observable or product
    # of two such observables. Joint truncated tilt factorizes.
    P=8*l*C+4*F
    # Covariance error <=3P; joint vs separately tilted product <=3P.
    # log Z difference for either tilt <= unnormalized L1 difference.
    R=max(Q(1),(3*E+3*P/e+1)/rate)
    return {"schema":"plane-two-block-gibbs-decoupling/v1","per_block_area":pack(S),
            "coupling":pack(l),"tolerance":pack(e),"localization_radius":pack(R),
            "strict_support_separation_required":pack(2*R),
            "expectation_error_prefactor":pack(P),"weight_exponent":pack(E),
            "decay_rate":pack(rate),"uniform_integrability":I,
            "connected_correlation_error_rule":"3*P*exp(E-rate*radius)",
            "separate_tilt_product_error_rule":"3*P*exp(E-rate*radius)",
            "log_partition_factorization_error_rule":"12*lambda*C*exp(E-rate*radius)",
            "homogeneous_infinite_volume_certified":False,
            "scope":"two disjoint bounded-support Wick perturbations, bounded 1-Lipschitz functions of real smeared fields with L1 test norm <=1"}


def verify_separation(mu,area,coupling,tolerance,c):
    try:
        return _same(c,separation(mu,area,coupling,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
