"""Exact finite Wick diagram cumulants and quartic perturbation obstruction."""
from fractions import Fraction as Q
from math import factorial,prod,comb
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def diagrams(vertices,degree,correlation):
    r=rational(correlation)
    if type(vertices) is not int or not 2<=vertices<=5 or type(degree) is not int or not 1<=degree<=4 or not 0<=r<=1:
        raise ValueError("2..5 vertices, degree 1..4, equicorrelation in [0,1]")
    n=vertices
    edges=[(i,j) for i in range(n) for j in range(i+1,n)]
    counts={}
    def walk(idx,remaining,active,den):
        if idx==len(edges):
            if any(remaining):
                return
            reached={0}
            for _ in range(n):
                for i,j in active:
                    if i in reached or j in reached:
                        reached.update((i,j))
            key="connected" if len(reached)==n else "disconnected"
            counts[key]=counts.get(key,Q(0))+Q(factorial(degree)**n,den)
            return
        i,j=edges[idx]
        for k in range(min(remaining[i],remaining[j])+1):
            rem=remaining[:]
            rem[i]-=k
            rem[j]-=k
            walk(idx+1,rem,active+([(i,j)] if k else []),den*factorial(k))
    walk(0,[degree]*n,[],1)
    conn=counts.get("connected",Q(0))
    disc=counts.get("disconnected",Q(0))
    factor=r**(n*degree//2) if n*degree%2==0 else Q(0)
    return {"schema":"equicorrelated-wick-connected-diagrams/v1","vertices":n,"degree":degree,
            "correlation":pack(r),"connected_pairing_count":pack(conn),
            "disconnected_pairing_count":pack(disc),
            "connected_cumulant":pack(conn*factor),"ordinary_moment":pack((conn+disc)*factor),
            "scope":"unit-variance Gaussian equicorrelation, normal-ordered vertices, connected pairing enumeration"}


def verify_diagrams(vertices,degree,correlation,c):
    try:
        return _same(c,diagrams(vertices,degree,correlation))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def perturbation(variance,order):
    v=rational(variance)
    n=order
    if v<=0 or type(n) is not int or not 5<=n<=128:
        raise ValueError("positive variance and order 5..128 required")
    def gaussian_even(k):
        return prod(range(1,2*k,2))*v**k
    # V=(X^2-3v)^2; exact E V^n by binomial expansion.
    moment=sum((comb(2*n,k)*(-3*v)**(2*n-k)*gaussian_even(k) for k in range(2*n+1)),Q(0))
    lower=gaussian_even(2*n)/(2*4**n*factorial(n))
    if moment/factorial(n)<lower:
        raise ArithmeticError("quartic lower bound failed")
    ratio=v*v*Q((4*n+1)*(4*n+3),4*(n+1))
    return {"schema":"quartic-perturbative-divergence/v1","order":n,"variance":pack(v),
            "shifted_quartic_moment":pack(moment),"absolute_taylor_coefficient":pack(moment/factorial(n)),
            "coefficient_lower":pack(lower),"successive_lower_bound_ratio":pack(ratio),
            "zero_radius_of_formal_coupling_series":True,
            "positive_real_coupling_partition_exists":True,
            "scope":"single Gaussian variable; obstruction to naive absolute Taylor expansion, not to nonperturbative construction"}


def verify_perturbation(variance,order,c):
    try:
        return _same(c,perturbation(variance,order))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
