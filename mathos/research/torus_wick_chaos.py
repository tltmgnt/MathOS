"""Integrated Wick chaos on T^2: exact finite moments and uniform cutoff tails."""
from fractions import Fraction as Q
from math import factorial
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research.torus_gaussian_field import mass,modes


def _convolve(A,B):
    C={}
    for (x,y),a in A.items():
        for (z,w),b in B.items():
            k=(x+z,y+w)
            C[k]=C.get(k,Q(0))+a*b
    return C


def _variance(u,N,d):
    A=modes(u,N)
    C={(0,0):Q(1)}
    for _ in range(d//2):
        C=_convolve(C,A)
    if d%2:
        D=_convolve(C,A)
    else:
        D=C
    return factorial(d)*sum(v*D.get((-x,-y),0) for (x,y),v in C.items())


def constants(mu,degree):
    u=mass(mu)
    if type(degree) is not int or not 1<=degree<=4:
        raise ValueError("Wick degree 1..4 required")
    A=max(Q(1),1/u**2)+24
    D=factorial(degree)*degree*A**(degree-1)*24
    return A,D,max(Q(1),D)


def modulus(mu,degree,level,test_sup=1):
    A,D,C=constants(mu,degree)
    L=rational(test_sup)
    if type(level) is not int or not 0<=level<=4096 or L<0:
        raise ValueError("dyadic level 0..4096 and nonnegative test bound required")
    return {"schema":"torus-wick-chaos-tail/v1","degree":degree,"dyadic_level":level,
            "test_sup":pack(L),"covariance_l4_upper":pack(A),
            "covariance_tail_l4_upper":pack(24*Q(5,6)**level),
            "wick_difference_l2_squared_upper":pack(L*L*D*Q(5,6)**level),
            "wick_difference_l2_upper":pack(L*C*Q(11,12)**level),
            "common_limit_for_square_and_spatial_cutoffs":True}


def verify_modulus(mu,degree,level,test_sup,c):
    try:
        return _same(c,modulus(mu,degree,level,test_sup))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def moments(mu,degree,small,large):
    u=mass(mu)
    A,D,C=constants(u,degree)
    if type(small) is not int or type(large) is not int or not 1<=small<=large<=4:
        raise ValueError("finite exact cutoff pair 1..4 required")
    a,b=_variance(u,small,degree),_variance(u,large,degree)
    k=small.bit_length()-1
    if not 0<=b-a<=D*Q(5,6)**k:
        raise ArithmeticError("Wick cross covariance mismatch")
    return {"schema":"torus-integrated-wick-moment/v1","degree":degree,
            "cutoffs":[small,large],"means":[pack(0),pack(0)],
            "variances":list(map(pack,(a,b))),"cross_covariance":pack(a),
            "difference_variance":pack(b-a),"point_counterterms":list(map(pack,(
                sum(modes(u,small).values()),sum(modes(u,large).values())))),
            "scope":"constant test, exact zero Fourier coefficient of covariance power"}


def verify_moments(mu,degree,small,large,c):
    try:
        return _same(c,moments(mu,degree,small,large))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
