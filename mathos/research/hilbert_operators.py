"""Exact rational finite-dimensional Hilbert operator certificates.

The Euclidean norm is the real l2 norm. A certificate of ||A|| <= q
uses positive semidefiniteness of q^2 I - A^T A, not sampled vectors.
The verifier checks the actual LDL^T identity with nonnegative pivots.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.rational_cohomology import matrix,_read,_transpose,_mul,_packed
from mathos.research.finite_spectral_gap import _ldl


def _gram_bound(A,q):
    A=_read(A)
    q=rational(q)
    if q<0:
        raise ValueError("nonnegative norm bound required")
    G=_mul(_transpose(A),A)
    n=A["cols"]
    return matrix(n,n,[[(q*q if i==j else 0)-G["entries"][i][j]
                        for j in range(n)] for i in range(n)])


def _verify_psd(B,w):
    if type(w) is not dict or set(w)!={"L","D"}:
        return False
    n=B["rows"]
    if B["cols"]!=n or len(w["D"])!=n:
        return False
    raw=w["L"]
    if raw["rows"]!=n or raw["cols"]!=n:
        return False
    L=matrix(n,n,[[unpack(v) for v in row] for row in raw["entries"]])
    D=[unpack(x) for x in w["D"]]
    if _packed(L)!=raw or any(x<0 for x in D):
        return False
    if any(L["entries"][i][j]!=int(i==j) for i in range(n) for j in range(i,n)):
        return False
    M=matrix(n,n,[[L["entries"][i][j]*D[j] for j in range(n)] for i in range(n)])
    return _mul(M,_transpose(L))==B


def norm_certificate(A,q):
    A=_read(A)
    q=rational(q)
    w=_ldl(_gram_bound(A,q))
    return {"version":"hilbert-operator-bound/v1","operator":_packed(A),
            "bound":pack(q),"status":"bounded" if w is not None else "inconclusive","ldl":w}


def verify_norm(A,q,c):
    try:
        A=_read(A)
        q=rational(q)
        return (type(c) is dict and set(c)=={"version","operator","bound","status","ldl"}
                and c["version"]=="hilbert-operator-bound/v1"
                and c["operator"]==_packed(A) and c["bound"]==pack(q)
                and c["status"]=="bounded" and _verify_psd(_gram_bound(A,q),c["ldl"]))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _vector(v,n):
    if type(v) is not list or len(v)!=n:
        raise ValueError("vector dimension mismatch")
    return [rational(x) for x in v]


def _apply(A,x):
    return [sum((a*b for a,b in zip(row,x)),Fraction(0)) for row in A["entries"]]


def _sub(a,b):
    return [x-y for x,y in zip(a,b)]


def _sq(x):
    return sum((a*a for a in x),Fraction(0))


def contraction(A,b,x,q):
    """A posteriori fixed-point bound for T(y)=Ay+b and ||A||<=q<1.

    Existence and uniqueness follow from completeness of real Euclidean
    space. The squared distance bound avoids approximate square roots.
    """
    A=_read(A)
    n=A["rows"]
    q=rational(q)
    if n!=A["cols"] or not 0<=q<1:
        raise ValueError("square strict contraction required")
    b,x=_vector(b,n),_vector(x,n)
    proof=norm_certificate(A,q)
    if proof["status"]!="bounded":
        return {"status":"inconclusive"}
    residual=_sub([a+c for a,c in zip(_apply(A,x),b)],x)
    r2=_sq(residual)
    return {"version":"affine-contraction/v1","status":"unique_fixed_point_bound",
            "norm":proof,"offset":[pack(a) for a in b],"point":[pack(a) for a in x],
            "residual":[pack(a) for a in residual],"residual_squared":pack(r2),
            "distance_squared_bound":pack(r2/(1-q)**2)}


def verify_contraction(A,b,x,q,c):
    try:
        A=_read(A)
        q=rational(q)
        n=A["rows"]
        if n!=A["cols"] or not 0<=q<1 or not verify_norm(A,q,c["norm"]):
            return False
        b,x=_vector(b,n),_vector(x,n)
        r=_sub([a+v for a,v in zip(_apply(A,x),b)],x)
        return c=={"version":"affine-contraction/v1","status":"unique_fixed_point_bound",
                   "norm":c["norm"],"offset":[pack(a) for a in b],"point":[pack(a) for a in x],
                   "residual":[pack(a) for a in r],"residual_squared":pack(_sq(r)),
                   "distance_squared_bound":pack(_sq(r)/(1-q)**2)}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def iterates(A,b,x,q,*,steps=None):
    """Stream Picard iterates with rigorous squared error bounds."""
    A=_read(A)
    n=A["rows"]
    b,x=_vector(b,n),_vector(x,n)
    q=rational(q)
    if steps is not None and (type(steps) is not int or steps<0):
        raise ValueError("invalid step count")
    if n!=A["cols"] or not 0<=q<1:
        raise ValueError("square strict contraction required")
    proof=norm_certificate(A,q)
    if not verify_norm(A,q,proof):
        raise ValueError("contraction not certified")
    i=0
    while steps is None or i<steps:
        y=[a+v for a,v in zip(_apply(A,x),b)]
        yield {"index":i,"point":[pack(a) for a in x],
               "distance_squared_bound":pack(_sq(_sub(y,x))/(1-q)**2)}
        x=y
        i+=1
