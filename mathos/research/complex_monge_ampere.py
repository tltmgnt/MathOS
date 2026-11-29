"""Exact complex Monge-Ampere density for potentials on a flat complex torus.

Use z_j=x_j+i*y_j, periods 2*pi and Hermitian background diag(a_j).
The potential is a finite real cosine series in x (independent of y).
G_phi=diag(a)+partial_z partial_bar_z phi = diag(a)+Hess_x(phi)/4.
Laurent coefficients are rational; the global positivity bound is
analytic and uniform, not a pointwise sample test.
"""
from fractions import Fraction as Q
from itertools import permutations
from math import prod
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research.kaehler_symbols import weights


def _put(A,k,c):
    v=A.get(k,Q(0))+c
    if v:
        A[k]=v
    elif k in A:
        del A[k]


def _add(A,B,s=1):
    C=A.copy()
    for k,c in B.items():
        _put(C,k,s*c)
    return C


def _mul(A,B):
    C={}
    for k,c in A.items():
        for l,d in B.items():
            _put(C,tuple(x+y for x,y in zip(k,l)),c*d)
    if len(C)>100000:
        raise ValueError("Laurent support cap exceeded")
    return C


def _record(A):
    return [[list(k),pack(c)] for k,c in sorted(A.items())]


def _potential(a,rows):
    n=len(a)
    if type(rows) is not list or len(rows)>24:
        raise ValueError("at most 24 cosine terms required")
    out={}
    for row in rows:
        if type(row) is not list or len(row)!=2:
            raise ValueError("expected [frequency,amplitude]")
        k,c=row
        if type(k) is not list or len(k)!=n or any(type(x) is not int or abs(x)>64 for x in k) or not any(k):
            raise ValueError("bounded nonzero integral frequency required")
        k=tuple(k)
        _put(out,min(k,tuple(-x for x in k)),rational(c))
    return out


def _hess(n,P):
    H=[[{} for _ in range(n)] for _ in range(n)]
    for k,c in P.items():
        for i in range(n):
            for j in range(n):
                for l in (k,tuple(-x for x in k)):
                    _put(H[i][j],l,-c*k[i]*k[j]/8)
    return H


def _bound(a,P):
    # Normalize by the background: each rank-one summand has
    # operator norm |c| sum_j k_j^2/a_j /4.
    return sum(abs(c)*sum(Q(x*x)/b for x,b in zip(k,a))/4
               for k,c in P.items())


def _matrix(a,P,t=Q(1)):
    n=len(a)
    z=(0,)*n
    H=_hess(n,P)
    return [[_add({z:a[i]} if i==j else {},H[i][j],t)
             for j in range(n)] for i in range(n)]


def _det(A,n):
    z=(0,)*n
    out={}
    for p in permutations(range(len(A))):
        v={z:Q(1)}
        for i,j in enumerate(p):
            v=_mul(v,A[i][j])
        out=_add(out,v,(-1)**sum(p[i]>p[j] for i in range(len(p)) for j in range(i+1,len(p))))
    return out


def _density(a,P,t):
    return {k:c/prod(a) for k,c in _det(_matrix(a,P,t),len(a)).items()}


def certificate(metric,rows,parameter=1):
    a=weights(metric)
    P=_potential(a,rows)
    t=rational(parameter)
    if not 0<=t<=1:
        raise ValueError("parameter in [0,1] required")
    B=_bound(a,P)*t
    if B>=1:
        raise ValueError("strict uniform metric positivity budget not met")
    n=len(a)
    rho=_density(a,P,t)
    if rho.get((0,)*n)!=1:
        raise ArithmeticError("Monge-Ampere total volume mismatch")
    if any(c!=rho.get(tuple(-x for x in k)) for k,c in rho.items()):
        raise ArithmeticError("real density symmetry failed")
    return {"schema":"flat-complex-monge-ampere/v1","metric":list(map(pack,a)),
            "potential_cosines":_record(P),"parameter":pack(t),
            "normalized_metric_perturbation_bound":pack(B),
            "relative_metric_bounds":[pack(1-B),pack(1+B)],
            "normalized_density":_record(rho),
            "density_bounds":[pack((1-B)**n),pack((1+B)**n)],
            "normalized_total_volume":pack(1),"globally_positive":True,
            "scope":"finite cosine potentials independent of imaginary coordinates on a flat complex torus"}


def verify_certificate(metric,rows,parameter,c):
    try:
        return _same(c,certificate(metric,rows,parameter))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def linearization(metric,rows,direction,parameter=1):
    a=weights(metric)
    P,V=_potential(a,rows),_potential(a,direction)
    t=rational(parameter)
    base=certificate(metric,rows,t)
    n=len(a)
    A=_matrix(a,P,t)
    H=_hess(n,V)
    # derivative by row multilinearity, independently by cofactors
    derivative={}
    cofactor={}
    for i in range(n):
        C=A[:]
        C[i]=H[i]
        derivative=_add(derivative,_det(C,n))
        for j in range(n):
            minor=[[v for k,v in enumerate(row) if k!=j] for l,row in enumerate(A) if l!=i]
            cofactor=_add(cofactor,_mul(_det(minor,n),H[i][j]),(-1)**(i+j))
    if derivative!=cofactor or derivative.get((0,)*n,0):
        raise ArithmeticError("linearized determinant identity failed")
    B=t*_bound(a,P)
    return {"schema":"flat-monge-ampere-linearization/v1","base":base,
            "direction_cosines":_record(V),
            "normalized_density_derivative":_record({k:c/prod(a) for k,c in derivative.items()}),
            "log_determinant_inverse_metric_relative_bounds":[pack(1/(1+B)),pack(1/(1-B))],
            "cofactor_relative_bounds":[pack((1-B)**(n-1)),pack((1+B)**(n-1))],
            "zero_mean_derivative":True,
            "scope":"Jacobi formula for exact Fourier determinant; bounds in background-normalized coordinates"}


def verify_linearization(metric,rows,direction,parameter,c):
    try:
        return _same(c,linearization(metric,rows,direction,parameter))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
