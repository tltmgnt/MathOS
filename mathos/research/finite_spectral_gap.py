"""Exact finite rational spectral-gap lower bounds by congruence replay.

For a real symmetric positive semidefinite operator H, certify
v^T H v >= delta ||v||^2 on (ker H)^perp. Not a continuum mass gap.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.rational_cohomology import (
    matrix,_read,_transpose,_mul,_kernel,_replay,_packed,rank_certificate,
)


def _symmetric(H):
    H=_read(H)
    if H["rows"]!=H["cols"] or H!=_transpose(H):
        raise ValueError("expected symmetric square matrix")
    return H


def _shifted(H,B,delta):
    n=H["rows"]
    shifted=matrix(n,n,[[H["entries"][i][j]-(delta if i==j else 0)
                         for j in range(n)] for i in range(n)])
    return _mul(_mul(_transpose(B),shifted),B)


def _ldl(A):
    """Unpivoted exact LDL^T for positive semidefinite matrices.

    A zero pivot must have a zero residual column; otherwise this
    certificate attempt fails. Negative pivots fail as well.
    """
    n=A["rows"]
    L=[[Fraction(int(i==j)) for j in range(n)] for i in range(n)]
    D=[]
    for j in range(n):
        d=A["entries"][j][j]-sum(L[j][k]**2*D[k] for k in range(j))
        if d<0:
            return None
        D.append(d)
        for i in range(j+1,n):
            r=A["entries"][i][j]-sum(L[i][k]*L[j][k]*D[k] for k in range(j))
            if d:
                L[i][j]=r/d
            elif r:
                return None
    return {"L":_packed(matrix(n,n,L)),"D":[pack(d) for d in D]}


def _complement(H,rank,orthogonal):
    R,pivots=_replay(H,rank)
    K=_kernel(R,pivots)
    R2,p2=_replay(_transpose(K),orthogonal)
    return _kernel(R2,p2)


def gap_certificate(H,delta):
    H=_symmetric(H)
    delta=rational(delta)
    if delta<=0:
        raise ValueError("positive gap bound required")
    rank=rank_certificate(H)
    K=_kernel(*_replay(H,rank))
    orthogonal=rank_certificate(_transpose(K))
    B=_complement(H,rank,orthogonal)
    if not B["cols"]:
        return {"status":"no_positive_sector"}
    ldl=_ldl(_shifted(H,B,delta))
    if ldl is None:
        return {"status":"inconclusive"}
    return {"version":"finite-gap/v1","status":"lower_bound","operator":_packed(H),
            "delta":pack(delta),"rank":rank,"orthogonal":orthogonal,
            "complement":_packed(B),"ldl":ldl}


def verify_gap(H,delta,cert):
    """Verify a positive bound by exact rank witnesses and PSD factorization.

    Failure or a non-certificate status is not evidence of gap closure.
    """
    try:
        H=_symmetric(H)
        delta=rational(delta)
        if (delta<=0 or type(cert) is not dict or
                set(cert)!={"version","status","operator","delta","rank","orthogonal","complement","ldl"}
                or cert["version"]!="finite-gap/v1" or cert["status"]!="lower_bound"
                or cert["operator"]!=_packed(H) or cert["delta"]!=pack(delta)):
            return False
        B=_complement(H,cert["rank"],cert["orthogonal"])
        if not B["cols"] or cert["complement"]!=_packed(B):
            return False
        A=_shifted(H,B,delta)
        n=A["rows"]
        w=cert["ldl"]
        if type(w) is not dict or set(w)!={"L","D"}:
            return False
        raw=w["L"]
        if raw["rows"]!=n or raw["cols"]!=n:
            return False
        L=matrix(n,n,[[unpack(x) for x in r] for r in raw["entries"]])
        if _packed(L)!=raw or len(w["D"])!=n:
            return False
        D=[unpack(x) for x in w["D"]]
        if any(x<0 for x in D):
            return False
        if any(L["entries"][i][j]!=(1 if i==j else 0)
               for i in range(n) for j in range(i,n)):
            return False
        M=matrix(n,n,[[L["entries"][i][j]*D[j] for j in range(n)] for i in range(n)])
        return _mul(M,_transpose(L))==A
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,ArithmeticError):
        return False


def lattice_gap(n,shape,links,delta):
    from mathos.research.yang_mills_engine import covariant_laplacian
    return gap_certificate(covariant_laplacian(n,shape,links),delta)


def verify_lattice_gap(n,shape,links,delta,cert):
    from mathos.research.yang_mills_engine import covariant_laplacian
    try:
        return verify_gap(covariant_laplacian(n,shape,links),delta,cert)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
