"""Local KP bounds for genuinely unbounded shifted Wick quartic potentials.

Positive quartic weights, bounded background and finite-range Gaussian
covariance. No analyticity in the coupling at zero is assumed.
"""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from math import factorial
from mathos.research.analytic_intervals import rational, pack
from mathos.research.local_polymer_rg import covariance, budget, _graph
from mathos.research.polynomial_forms import _same


def _majorant(q, variance, background, wick):
    # ||(Y^2-3v)^2||_q <= 16||X^4||_q+16 B^4+18v^2.
    return 16*(4*q)**2*variance**2+16*background**4+18*wick**2


def criterion(points,shells,coupling,background,wick_variance,weight=2,
              fluctuation_radius=1):
    """Degree-color Hölder bound, including marked large-fluctuation sites."""
    C=covariance(points,shells)
    g,B,v,w,R=map(rational,(coupling,background,wick_variance,weight,fluctuation_radius))
    if min(g,B,v)<0 or w<=1 or R<=0:
        raise ValueError("nonnegative parameters, weight >1 and positive radius required")
    degree=max(map(len,_graph(C)))
    q=degree+1
    sigma=max(C[i][i] for i in range(len(C)))
    M=_majorant(2*q,sigma,B,v)
    e=g*M
    # At each marked site use Cauchy-Schwarz and Gaussian moment Markov.
    delta=min(Q(1),max(Q(1),2*q*sigma)/R)
    kp=budget(degree,e,w) if e<1 else None
    return {"schema":"unbounded-quartic-local-kp/v1",
            "degree":degree,"color_count_upper":q,"variance_upper":pack(sigma),
            "single_site_activity_upper":pack(e),
            "marked_site_extra_factor":pack(delta),
            "kp":kp,"kp_holds":kp is not None and kp["kp_holds"],
            "scope":"bounded background, unbounded real fluctuations, fixed degree and variance"}


def _mul(a,b):
    c={}
    for i,x in a.items():
        for j,y in b.items():
            k=tuple(u+v for u,v in zip(i,j))
            c[k]=c.get(k,Q(0))+x*y
    return {k:v for k,v in c.items() if v}


def activity(points,shells,fields,coupling,wick_variance,sites,order=2):
    """Enclose E prod_{i in S}(exp(-g V_i)-1) by finite Wick moments.

    Inclusion-exclusion of positive exponentials and one-sided Taylor
    remainder. No convergent perturbation series is used.
    """
    C0=covariance(points,shells)
    n=len(C0)
    f=list(map(rational,fields))
    g,v=map(rational,(coupling,wick_variance))
    S=list(sites)
    if (len(f)!=n or min(g,v)<0 or not S or len(S)>5 or
        len(set(S))!=len(S) or any(type(i) is not int or not 0<=i<n for i in S)
        or type(order) is not int or not 0<=order<=4):
        raise ValueError("invalid parameters or finite Wick enumeration cap exceeded")
    C=[[C0[i][j] for j in S] for i in S]
    means=[f[i] for i in S]
    k=len(S)
    zero=(0,)*k
    @lru_cache(None)
    def moment(p):
        if not any(p):
            return Q(1)
        i=next(i for i,a in enumerate(p) if a)
        r=list(p); r[i]-=1
        value=means[i]*moment(tuple(r))
        for j,a in enumerate(r):
            if a:
                t=r[:]; t[j]-=1
                value+=a*C[i][j]*moment(tuple(t))
        return value
    def exp_interval(T):
        polynomial={zero:9*v*v*len(T)}
        for i in T:
            for power,c in ((2,-6*v),(4,Q(1))):
                p=list(zero);p[i]=power
                polynomial[tuple(p)]=c
        power={zero:Q(1)}
        total=Q(1)
        for j in range(1,order+2):
            power=_mul(power,polynomial)
            m=sum(c*moment(p) for p,c in power.items())
            if m<0:
                raise ArithmeticError("negative moment of nonnegative potential")
            term=(-g)**j*m/factorial(j)
            if j<=order:
                total+=term
            else:
                return max(Q(0),min(total,total+term)),min(Q(1),max(total,total+term))
    lo=hi=Q(0)
    for size in range(k+1):
        for T in combinations(range(k),size):
            a,b=exp_interval(T)
            if (k-size)%2:
                lo-=b;hi-=a
            else:
                lo+=a;hi+=b
    c=criterion(points,shells,g,max(map(abs,f)),v)
    from mathos.research.analytic_intervals import unpack
    magnitude=min(Q(1),unpack(c["single_site_activity_upper"])**k)
    lo=max(lo,-magnitude if k%2 else Q(0))
    hi=min(hi,Q(0) if k%2 else magnitude)
    if lo>hi:
        raise ArithmeticError("inconsistent activity bounds")
    return {"schema":"quartic-wick-activity/v1","sites":S,"order":order,
            "interval":list(map(pack,(lo,hi))),"local_criterion":c}


def verify_activity(points,shells,fields,coupling,wick_variance,sites,order,certificate):
    try:
        return _same(certificate,activity(points,shells,fields,coupling,wick_variance,sites,order))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
