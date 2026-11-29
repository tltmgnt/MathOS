"""Weak localized Wick Gibbs perturbations with a finite dependency graph.

Unit square cells on Z^2; continuum scalar field is the spatially
truncated plane heat-kernel field of plane_wick_local. No UV cutoff
is needed in the limiting local Wick integrals. R is held fixed.
"""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import plane_wick_local as wl
from mathos.research.polynomial_forms import _same


def criterion(mu,radius,coupling):
    u,S=wl._data(mu,1)
    l=rational(coupling)
    if type(radius) is not int or not 1<=radius<=4 or l<0:
        raise ValueError("integer localization radius 1..4 and nonnegative coupling required")
    # Edges if max-norm cell index distance <=2R+1.
    jump=2*radius+1
    p=(jump+1)**2
    D=(2*jump+1)**2-1
    _,_,C=wl.constants(u,1,4)
    K=16
    while 8*C*K**6*Q(1,2)**K>Q(1,2):
        K*=2
        if K>4096:
            raise ArithmeticError("local tail search cap exceeded")
    U=wl.threshold(u,1,K+1)
    # For 2p lambda <=1/U_(K+1), the Nelson tail proof works
    # with the same K, and E exp(2p lambda V_-) <= e+1 <4.
    small=1/(2*p*U)
    A=4+1/u
    V2=max(Q(1),factorial(4)*A**4)
    Vp=(2*p-1)**2*V2
    # ||e^-lambda V -1||_p <=4 lambda Vp.
    budget=Q(1,36*(D+1)**2)
    cap=min(small,budget/(8*Vp))
    eta=4*l*Vp
    z=budget/8
    q=9*budget*D**2
    S0=9*budget/(1-q)
    if not q<1 or (D+1)*S0>1:
        raise ArithmeticError("weighted KP budget failed")
    return {"schema":"localized-continuum-polymer-criterion/v1",
            "mass_squared":pack(u),"radius":radius,"coupling":pack(l),
            "dependency_jump":jump,"degree_bound":D,"color_count":p,
            "nelson_level":K,"nelson_threshold_next":pack(U),
            "weight_l2p_upper_if_small":pack(4),"wick_l2p_upper":pack(Vp),
            "uniform_coupling_cap":pack(cap),"unmarked_activity_norm_upper":pack(eta),
            "marked_activity_budget":pack(budget),"bounded_source_radius":pack(z),
            "weighted_anchored_polymer_sum_upper":pack(S0),
            "kp_coefficient":pack((D+1)*S0),
            "sufficient_condition_holds":l<=cap,
            "full_untruncated_plane_certified":False,
            "scope":"continuum UV limit at fixed finite spatial noise radius; arbitrary finite cell subsets and couplings <=cap"}


def verify_criterion(mu,radius,coupling,c):
    try:
        return _same(c,criterion(mu,radius,coupling))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def polynomial_source(mu,radius,coupling,degree,test_l2_budget=1):
    c=criterion(mu,radius,coupling)
    if not c["sufficient_condition_holds"]:
        raise ValueError("weak coupling condition failed")
    if type(degree) is not int or not 0<=degree<=8:
        raise ValueError("polynomial degree 0..8 required")
    u=rational(mu)
    L=rational(test_l2_budget)
    if not 0<L<=64:
        raise ValueError("positive L2 test budget <=64 required")
    p=c["color_count"]
    # Each smeared Gaussian has variance <= L^2/mu.
    # Holder on product, ||X||_(2pd) <= 2pd * sqrt(var).
    H=max(Q(1),2*p*max(1,degree)*max(Q(1),L/u,L))**degree
    z=unpack(c["bounded_source_radius"])/H
    return {"schema":"localized-continuum-polynomial-source/v1",
            "degree":degree,"test_l2_budget":pack(L),"polynomial_l2p_upper":pack(H),
            "source_radius":pack(z),"criterion":c,
            "scope":"product of real smooth smeared fields supported in one unit cell"}


def verify_polynomial_source(mu,radius,coupling,degree,test_l2_budget,c):
    try:
        return _same(c,polynomial_source(mu,radius,coupling,degree,test_l2_budget))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
