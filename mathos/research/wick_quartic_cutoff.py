"""Quantitative cutoff removal for stationary OU Wick-quartic interaction.

Covariance exp(-m|t-s|), variance one. V=(X^2-3)^2=:X^4:+6.
All times in a fixed symmetric finite interval [-T,T].
"""
from fractions import Fraction as Q
from math import prod
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same


def _data(mass,coupling,half_window):
    m,l,T=map(rational,(mass,coupling,half_window))
    if m<=0 or l<0 or T<=0 or max(m,l,T)>64:
        raise ValueError("positive mass/window, nonnegative coupling, all <=64 required")
    return m,l,T


def _moment(degree):
    return prod(range(1,2*degree,2))


def _decay(g,x):
    a,b=g.exp(g.box(x))
    return 1/b,1/a


def cutoff(mass,coupling,half_window,subdivisions,degree=2,bits=64):
    m,l,T=_data(mass,coupling,half_window)
    if (type(subdivisions) is not int or not 1<=subdivisions<=10**9
            or type(degree) is not int or not 0<=degree<=16
            or type(bits) is not int or not 24<=bits<=128):
        raise ValueError("invalid cutoff, degree or precision")
    g=Grid(bits)
    h=T/subdivisions
    z=_decay(g,12*l*T)[0]
    # Wick chaos: E(V(X)-V(Y))^2 = 48(1-r^4).
    action2=(2*T*l)**2*192*m*h
    weight=min(Q(1),_sqrt(g,action2)[1])
    M=_moment(degree)
    # Both weights <=1; both normalizations >= z.
    error=2*_sqrt(g,Q(M))[1]*weight/(z*z) if degree else Q(0)
    return {"schema":"wick-quartic-ou-cutoff/v1","mass":pack(m),"coupling":pack(l),
            "half_window":pack(T),"subdivisions_per_half":subdivisions,"mesh":pack(h),
            "degree":degree,"gaussian_even_moment_bound":M,
            "partition_lower":pack(z),"action_difference_l2_squared_upper":pack(action2),
            "weight_difference_l2_upper":pack(weight),
            "schwinger_moment_error_upper":pack(error),
            "reflection_symmetric_trapezoid":True,
            "scope":"continuous OU paths on a fixed finite time interval; Wick-ordered quartic, not relativistic gauge QFT"}


def verify_cutoff(mass,coupling,half_window,subdivisions,degree,bits,c):
    try:
        return _same(c,cutoff(mass,coupling,half_window,subdivisions,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def reflection(mass,coupling,half_window,subdivisions,monomials,coefficients,bits=64):
    m,l,T=_data(mass,coupling,half_window)
    if (type(monomials) is not list or not 1<=len(monomials)<=32
            or type(coefficients) is not list or len(coefficients)!=len(monomials)):
        raise ValueError("1..32 monomials and matching coefficients required")
    degrees=[]
    for row in monomials:
        if type(row) is not list or len(row)>8 or any(not 0<=rational(t)<=T for t in row):
            raise ValueError("positive-half time monomials of degree <=8 required")
        degrees.append(len(row))
    cs=list(map(rational,coefficients))
    from mathos.research.analytic_intervals import unpack
    error=Q(0)
    for i,a in enumerate(cs):
        for j,b in enumerate(cs):
            d=degrees[i]+degrees[j]
            c=cutoff(m,l,T,subdivisions,d,bits)
            error+=abs(a*b)*unpack(c["schwinger_moment_error_upper"])
    return {"schema":"wick-quartic-reflection-limit/v1",
            "monomials":[list(map(lambda t:pack(rational(t)),row)) for row in monomials],
            "coefficients":list(map(pack,cs)),"quadratic_form_error_upper":pack(error),
            "reflection_nonnegative_by_markov_factorization":True,
            "all_fixed_polynomial_tests_converge":True,
            "scope":"conditional independence of stationary OU halves given X0 and factorized nonnegative interaction weights"}


def verify_reflection(mass,coupling,half_window,subdivisions,monomials,coefficients,bits,c):
    try:
        return _same(c,reflection(mass,coupling,half_window,subdivisions,monomials,coefficients,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
