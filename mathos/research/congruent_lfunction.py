"""Mellin central value/derivative for odd squarefree congruent curves.

Classical modularity, conductor N=32*d^2, additive bad primes and
root number by d mod 8 are mathematical dependencies. Exact finite
Euler coefficients and outward rational exponential tails are replayed.
"""
from fractions import Fraction as Q
from math import isqrt
from mathos.research import bsd_engine as ec
from mathos.research.analytic_intervals import Grid,pack
from mathos.research.zeta_li_spectral import _pi
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same
from mathos.research.split_two_descent import rank_bounds


def _data(d):
    if type(d) is not int or not 1<=d<=99 or d%2==0:
        raise ValueError("odd positive squarefree d <=99 required")
    if any(d%(p*p)==0 for p in range(2,isqrt(d)+1)):
        raise ValueError("squarefree parameter required")
    return ec.curve(-d*d,0),32*d*d,1 if d%8 in (1,3) else -1


def coefficients(d,terms):
    E,N,w=_data(d)
    if type(terms) is not int or not 1<=terms<=512:
        raise ValueError("terms 1..512 required")
    a=[0,1]+[0]*(terms-1)
    traces={}
    for p in range(2,terms+1):
        if not ec._prime(p):
            continue
        if N%p==0:
            traces[p]=0
        else:
            # Includes p=3, good reduction for this family when 3 does not divide d.
            count=1+sum(1 if z==0 else 2 if pow(z,(p-1)//2,p)==1 else 0
                        for x in range(p) for z in [(x*x*x-d*d*x)%p])
            traces[p]=p+1-count
            if traces[p]**2>4*p:
                raise ArithmeticError("Hasse bound failed")
    for n in range(2,terms+1):
        p=next(p for p in traces if n%p==0)
        m=n//p
        a[n]=traces[p]*a[m]-(p*a[m//p] if m%p==0 and N%p else 0)
    return {"schema":"congruent-l-coefficients/v1","curve":E,"conductor":N,
            "root_number":w,"terms":terms,"coefficients":a[1:],
            "prime_traces":[[p,v] for p,v in traces.items()],
            "arithmetic_inputs":"classical conductor, additive factors, root number and modularity"}


def verify_coefficients(d,terms,c):
    try:
        return _same(c,coefficients(d,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _e1(g,c,n,end,subdivisions):
    """E1(c*n)=integral_1^infty exp(-c*n*t)/t dt.
    The integrand decreases. Right/left sums and exponential tail
    are rational outward enclosures, not floating quadrature.
    """
    z=g.scale_by(c,n)
    h=Q(1,subdivisions)
    ratio=g.exp(g.scale_by(z,-h))
    v=g.exp(g.neg(z))
    lo=hi=Q(0)
    for j in range((end-1)*subdivisions):
        t=1+j*h
        hi+=h*v[1]/t
        v=g.mul(v,ratio)
        lo+=h*v[0]/(t+h)
    hi+=v[1]/(z[0]*end)
    return g.box(lo,hi)


def central(d,terms=64,bits=48,end=24,subdivisions=16):
    """For c=2*pi/sqrt(N), L(1)=(1+w) sum a_n exp(-cn)/n.
    If w=-1, L(1)=0 and L'(1)=2 sum a_n E1(cn)/n.
    |a_n|<=tau(n)*sqrt(n)<=2n bounds the omitted tail.
    """
    if type(bits) is not int or not 32<=bits<=128:
        raise ValueError("precision 32..128 required")
    if type(end) is not int or not 2<=end<=64 or type(subdivisions) is not int or not 1<=subdivisions<=64:
        raise ValueError("quadrature endpoint 2..64 and subdivisions 1..64 required")
    data=coefficients(d,terms)
    N,w=data["conductor"],data["root_number"]
    g=Grid(bits)
    c=g.div(g.scale_by(_pi(g),2),_sqrt(g,Q(N)))
    r=g.exp(g.neg(c))[1]
    if not 0<r<1:
        raise ValueError("insufficient precision for geometric tail")
    total=g.box(0)
    for n,a in enumerate(data["coefficients"],1):
        if a:
            kernel=g.exp(g.scale_by(c,-n)) if w==1 else _e1(g,c,n,end,subdivisions)
            total=g.add(total,g.scale_by(kernel,Q(2*a,n)))
    # E1(cn) <= exp(-cn)/(cn) <= exp(-cn)/c.
    tail=4*r**(terms+1)/(1-r)*(1 if w==1 else 1/c[0])
    value=g.widen(total,tail)
    nonzero=value[0]>0 or value[1]<0
    return {"schema":"congruent-central-mellin/v1","data":data,"bits":bits,
            "end":end,"subdivisions":subdivisions,"mellin_scale":list(map(pack,c)),
            "target":"L(1)" if w==1 else "L'(1)",
            "central_value_exact_zero":w==-1,"interval":list(map(pack,value)),
            "series_tail_upper":pack(tail),
            "analytic_rank":(0 if w==1 else 1) if nonzero else None,
            "scope":"modularity and classical local arithmetic inputs; no general rank inference"}


def verify_central(d,terms,bits,end,subdivisions,c):
    try:
        return _same(c,central(d,terms,bits,end,subdivisions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compare_rank(d,points,local_tests,terms=64,bits=48,end=24,subdivisions=16):
    _data(d)
    algebra=rank_bounds([-d,0,d],points,local_tests)
    analytic=central(d,terms,bits,end,subdivisions)
    r=analytic["analytic_rank"]
    return {"schema":"congruent-scoped-rank-comparison/v1","algebraic":algebra,
            "analytic":analytic,"rank_equality_certified":r is not None and
            algebra["rank_lower"]==algebra["rank_upper"]==r,
            "leading_coefficient_formula_certified":False,"global_bsd_certified":False}


def verify_comparison(d,points,local_tests,terms,bits,end,subdivisions,c):
    try:
        return _same(c,compare_rank(d,points,local_tests,terms,bits,end,subdivisions))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
