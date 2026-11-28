"""Quantitative compactness and weak convergence in real sequence Hilbert spaces.

Weighted l2 balls admit explicit finite epsilon nets in ordinary l2.
Weak convergence of moving-coordinate perturbations is certified for
all l2 tests mathematically, with computable moduli for represented tests.
"""
from fractions import Fraction
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.infinite_hilbert import _vector,_vrecord,_entry,_norm,tail_modulus,fourier_energy


def _params(energy,order,epsilon):
    B,e=map(rational,(energy,epsilon))
    if B<0 or e<=0 or type(order) is not int or order<1:
        raise ValueError("nonnegative squared energy, positive weight order and tolerance required")
    return B,order,e


def compactness(energy,order,epsilon):
    """Finite epsilon net for sum (1+j)^order |x_j|^2 <= energy.

    The omitted squared tail is <= B/(1+N)^order. Round each
    of the first N coordinates to a grid of spacing epsilon/(2N).
    The centers are finite support and need not lie in the ball.
    """
    B,s,e=_params(energy,order,epsilon)
    N=0
    if 4*B>=e*e:
        lo,hi=0,1
        while 4*B>=e*e*(1+hi)**s:
            lo,hi=hi,2*hi
        while hi-lo>1:
            mid=(lo+hi)//2
            if 4*B<e*e*(1+mid)**s:
                hi=mid
            else:
                lo=mid
        N=hi
    h=e/(2*max(1,N))
    # Integer coordinate radius >= sqrt(B). No floating square root.
    k=isqrt(B.numerator//B.denominator)
    if k*k<B:
        k+=1
    m=-((-k/h).numerator//(-k/h).denominator) if k else 0
    # m is ceil(k/h).
    tail=B/(1+N)**s
    rounding=N*h*h/4
    if tail+rounding>=e*e:
        raise ArithmeticError("net radius estimate failed")
    return {"version":"weighted-l2-compactness/v1","energy":pack(B),"order":s,
            "epsilon":pack(e),"dimension":N,"spacing":pack(h),
            "grid_radius":m,"tail_squared_bound":pack(tail),
            "rounding_squared_bound":pack(rounding)}


def verify_compactness(energy,order,epsilon,c):
    try:
        return c==compactness(energy,order,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def centers(energy,order,epsilon,c):
    """Lazily enumerate the certified finite net; no materialized net."""
    if not verify_compactness(energy,order,epsilon,c):
        raise ValueError("invalid net certificate")
    N,m,h=c["dimension"],c["grid_radius"],unpack(c["spacing"])
    indices=[-m]*N
    while True:
        yield [pack(i*h) for i in indices]
        j=N-1
        while j>=0 and indices[j]==m:
            indices[j]=-m
            j-=1
        if j<0:
            return
        indices[j]+=1


def locate(v,energy,order,epsilon,c):
    """Check membership of a represented infinite vector and find its center."""
    if not verify_compactness(energy,order,epsilon,c):
        raise ValueError("invalid net certificate")
    p,a,r=_vector(v)
    B,s,e=_params(energy,order,epsilon)
    weighted=unpack(fourier_energy(v,s)["energy"])
    if weighted>B:
        raise ValueError("vector exceeds weighted energy budget")
    N,m,h=c["dimension"],c["grid_radius"],unpack(c["spacing"])
    xs=[_entry(p,a,r,j) for j in range(N)]
    grid=[(x/h+Fraction(1,2)).__floor__() for x in xs]
    if any(abs(i)>m for i in grid):
        raise ArithmeticError("grid coverage failed")
    center=[i*h for i in grid]
    error=_norm(p,a,r)-sum((x*x for x in xs),Fraction(0))+sum(
        ((x-y)**2 for x,y in zip(xs,center)),Fraction(0))
    if not 0<=error<e*e:
        raise ArithmeticError("net distance bound failed")
    return {"version":"weighted-l2-net-location/v1","net":c,"vector":_vrecord(p,a,r),
            "weighted_energy":pack(weighted),"center":[pack(x) for x in center],
            "error_squared":pack(error)}


def verify_location(v,energy,order,epsilon,c):
    try:
        return c==locate(v,energy,order,epsilon,c["net"])
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def moving_mode(limit,amplitude,offset,*,decaying=False):
    """Sequence x_n = limit + a e_(n+offset), or a/(n+1) times that mode.

    Since each l2 test has coordinates tending to zero, bounded moving
    amplitudes converge weakly. Exact strong error is |amplitude_n|.
    """
    p,a,r=_vector(limit)
    b=rational(amplitude)
    if type(offset) is not int or offset<0 or type(decaying) is not bool:
        raise ValueError("natural offset and boolean decay flag required")
    # ||x_n||^2 <= 2||limit||^2+2a^2.
    return {"version":"moving-l2-mode/v1","limit":_vrecord(p,a,r),
            "amplitude":pack(b),"offset":offset,"decaying":decaying,
            "uniform_norm_squared_bound":pack(2*_norm(p,a,r)+2*b*b),
            "status":"strong_and_weak" if decaying or b==0 else "weak_not_strong"}


def verify_moving_mode(limit,amplitude,offset,c,*,decaying=False):
    try:
        return c==moving_mode(limit,amplitude,offset,decaying=decaying)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def weak_modulus(limit,amplitude,offset,test,epsilon,*,decaying=False):
    """For all n>=N, |<x_n-limit,test>|<epsilon.

    A tail norm of the test bounds each later coordinate. This is a
    computable sufficient modulus, not necessarily the smallest.
    """
    seq=moving_mode(limit,amplitude,offset,decaying=decaying)
    p,a,r=_vector(test)
    b=abs(rational(amplitude))
    e=rational(epsilon)
    if e<=0:
        raise ValueError("positive tolerance required")
    t=None if b==0 else tail_modulus(test,e/b)
    N=0 if t is None else max(0,t["terms"]-offset)
    return {"version":"moving-l2-weak-modulus/v1","sequence":seq,
            "test":_vrecord(p,a,r),"epsilon":pack(e),"test_tail":t,"index":N}


def verify_weak_modulus(limit,amplitude,offset,test,epsilon,c,*,decaying=False):
    try:
        return c==weak_modulus(limit,amplitude,offset,test,epsilon,decaying=decaying)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def norm_limit(limit,amplitude,offset,*,decaying=False):
    """Exact limit of squared norms and its lower semicontinuity gap.

    Cross terms vanish by weak convergence. For constant amplitude
    the gap is a^2; for vanishing amplitude it is zero.
    """
    seq=moving_mode(limit,amplitude,offset,decaying=decaying)
    p,a,r=_vector(limit)
    gap=0 if decaying else rational(amplitude)**2
    L=_norm(p,a,r)
    return {"version":"moving-l2-norm-limit/v1","sequence":seq,
            "limit_norm_squared":pack(L),"sequence_norm_squared_limit":pack(L+gap),
            "lower_semicontinuity_gap":pack(gap)}


def verify_norm_limit(limit,amplitude,offset,c,*,decaying=False):
    try:
        return c==norm_limit(limit,amplitude,offset,decaying=decaying)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
