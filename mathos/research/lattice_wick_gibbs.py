"""Uniform Nelson integrability and quantitative interacting fixed-torus limits.

Symbolic exponential bounds avoid evaluating enormous cutoff moduli.
Densities live on a common Gaussian coordinate space; projected
field laws are compared in bounded Lipschitz distance, not TV.
"""
from fractions import Fraction as Q
from math import ceil, factorial
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.torus_gaussian_field import mass
from mathos.research.lattice_wick_universality import constants
from mathos.research.polynomial_forms import _same


def threshold(mu,k):
    u=mass(mu)
    if type(k) is not int or k<0:
        raise ValueError("nonnegative level required")
    return 12*(1/u+32*(k+3))**2


def integrability(mu,exponent):
    u=mass(mu)
    l=rational(exponent)
    if not 0<=l<=32:
        raise ValueError("exponent in [0,32] required")
    # The high-mode estimate is independent of stencil.
    _,_,C,_=constants(u,0,4)
    K=80
    while 8*C*K**6*Q(11,12)**K>Q(1,2):
        K*=2
        if K>16384:
            raise ArithmeticError("Nelson threshold search cap exceeded")
    # U_(k+1)<=12*(1/u+160)^2*k^2 for k>=1.
    K=max(K,ceil(24*l*(1/u+160)**2))
    U=threshold(u,K)
    return {"schema":"uniform-lattice-wick-nelson/v1","mass_squared":pack(u),
            "exponent_parameter":pack(l),"initial_tail_level":K,
            "negative_tail_threshold":pack(U),"exponent":pack(l*U),
            "tail_rule":"P(V_N < -U_k)<=2^(-2*k^3) for k>=K",
            "moment_upper_rule":"E exp(exponent_parameter * max(0,-V_N)) <= exp(exponent)+1",
            "partition_lower":pack(1),"uniform_in_mesh_and_stencil":True,
            "scope":"fixed volume, positive squared mass; classical Gaussian hypercontractivity"}


def verify_integrability(mu,exponent,c):
    try:
        return _same(c,integrability(mu,exponent))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def universality(mu,stencil,coupling,tolerance):
    u=mass(mu)
    c,l,e=map(rational,(stencil,coupling,tolerance))
    if not 0<=l<=8 or not 0<e<1:
        raise ValueError("coupling in [0,8] and tolerance in (0,1) required")
    _,_,_,M=constants(u,c,4)
    F=20+36*(Q(1,12)+c)
    I=integrability(u,2*l)
    E=unpack(I["exponent"])/2
    # TV <=4*l*M exp(E-k/12). For bounded 1-Lipschitz tests
    # on H^-1, add twice TV and the weighted field error.
    P=8*l*M+2*F
    k=ceil(12*(E+P/e))
    return {"schema":"interacting-lattice-torus-universality/v1","mass_squared":pack(u),
            "stencil":pack(c),"coupling":pack(l),"tolerance":pack(e),
            "sufficient_dyadic_level":k,"odd_lattice_size_rule":"N>=2^(2*level+3)",
            "density_tv_prefactor":pack(4*l*M),"bounded_lipschitz_prefactor":pack(P),
            "error_exponent_rule":"exp(E-level/12)","E":pack(E),
            "uniform_weight_l2_certificate":I,
            "same_fixed_volume_phi4_limit":True,"projected_field_tv_certified":False,
            "lattice_reflection_positivity_for_all_stencils":False,
            "physical_mass_gap_certified":False}


def verify_universality(mu,stencil,coupling,tolerance,c):
    try:
        return _same(c,universality(mu,stencil,coupling,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def schwinger(mu,stencil,coupling,tolerance,degree,max_frequency):
    """Products of orthonormal real Fourier coordinate tests, fixed degree."""
    u=mass(mu)
    c,l,e=map(rational,(stencil,coupling,tolerance))
    if not 0<=l<=8 or not 0<e<1 or type(degree) is not int or not 0<=degree<=8:
        raise ValueError("invalid coupling, tolerance or degree")
    if type(max_frequency) is not int or not 0<=max_frequency<=1000000:
        raise ValueError("bounded maximum coordinate frequency required")
    _,_,_,M=constants(u,c,4)
    I=integrability(u,4*l)
    E=unpack(I["exponent"])/4
    # For d>=1, Gaussian Holder bounds the product L2 norm by H,
    # and the product difference L2 norm by J*2^-level, via
    # telescoping and common Gaussian coordinates.
    H=Q(factorial(2*degree))*max(Q(1),1/u)**degree
    J=degree*H*max(Q(1),256*(Q(1,12)+c))
    # Normalized density L2 difference <=108*l*M exp(2E-k/12);
    # normalized lattice density L2 norm <=2 exp(E).
    P=2*J+108*l*M*H if degree else Q(0)
    k=max(max_frequency.bit_length(),ceil(12*(2*E+P/e))) if degree else 0
    return {"schema":"interacting-fourier-schwinger-modulus/v1","degree":degree,
            "maximum_frequency":max_frequency,"tolerance":pack(e),
            "sufficient_dyadic_level":k,"odd_lattice_size_rule":"N>=2^(2*level+3)",
            "polynomial_l2_upper":pack(H),"moment_error_prefactor":pack(P),
            "E":pack(E),"error_exponent_rule":"exp(2*E-level/12)",
            "uniform_weight_l4_certificate":I,
            "scope":"fixed finite products of real Fourier coordinates; no infinite-volume Schwinger convergence"}


def verify_schwinger(mu,stencil,coupling,tolerance,degree,max_frequency,c):
    try:
        return _same(c,schwinger(mu,stencil,coupling,tolerance,degree,max_frequency))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
