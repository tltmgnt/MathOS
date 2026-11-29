"""Uniform fixed-torus Wick chaos convergence for two positive lattice stencils."""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import rational,pack
from mathos.research.torus_gaussian_field import mass
from mathos.research.polynomial_forms import _same


def constants(mu,stencil,degree=4):
    u=mass(mu)
    c=rational(stencil)
    if not 0<=c<=4 or type(degree) is not int or not 1<=degree<=4:
        raise ValueError("stencil in [0,4] and degree 1..4 required")
    A=4*(max(Q(1),1/u**2)+24)
    D=factorial(degree)*degree*A**(degree-1)*96
    # Compare the two low-frequency fields via their cross covariance.
    B=2*factorial(degree)*degree*A**(degree-1)*36*(Q(1,12)+c)
    C=max(Q(1),D)
    return A,D,C,2*C+max(Q(1),B)


def convergence(mu,stencil,degree,level):
    A,D,C,M=constants(mu,stencil,degree)
    if type(level) is not int or not 0<=level<=4096:
        raise ValueError("dyadic level 0..4096 required")
    c=rational(stencil)
    F=20+36*(Q(1,12)+c)
    return {"schema":"lattice-wick-universality/v1","degree":degree,
            "stencil":pack(c),"dyadic_level":level,
            "low_cutoff_rule":"K=2^level","odd_lattice_size_rule":"N>=2^(2*level+3)",
            "uniform_covariance_l4_upper":pack(A),
            "lattice_high_chaos_l2_squared_upper":pack(D*Q(5,6)**level),
            "common_continuum_chaos_l2_upper":pack(M*Q(11,12)**level),
            "field_h_minus_one_l2_upper":pack(F*Q(1,2)**level),
            "chaos_constant":pack(M),"field_constant":pack(F),
            "includes_discrete_alias_terms":True,
            "scope":"fixed torus, common Fourier Gaussian coordinates; analytic estimates beyond numerical caps"}


def verify_convergence(mu,stencil,degree,level,c):
    try:
        return _same(c,convergence(mu,stencil,degree,level))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
