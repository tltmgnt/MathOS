"""Cech cohomology of O(k) on projective space via Laurent monomials.

The standard affine cover is acyclic for quasi-coherent sheaves;
its Cech complex splits as the direct sum of exponent-weight complexes.
This is a classical scheme-cohomology computation, not a generic
algorithm for arbitrary sheaves.
"""
from itertools import combinations
from math import comb
from mathos.research import rational_cohomology as rc
from mathos.research.polynomial_forms import _same


def _params(n,k):
    if type(n) is not int or not 1<=n<=5 or type(k) is not int or abs(k)>10000:
        raise ValueError("projective dimension 1..5 and |twist|<=10000 required")


def monomial(n,k,exponents):
    _params(n,k)
    if type(exponents) is not list or len(exponents)!=n+1 or any(type(v) is not int for v in exponents) or sum(exponents)!=k:
        raise ValueError("integer exponents of total twist required")
    neg={i for i,v in enumerate(exponents) if v<0}
    faces=[[s for s in combinations(range(n+1),j+1) if neg.issubset(s)] for j in range(n+1)]
    maps=[]
    for a,b in zip(faces,faces[1:]):
        idx={s:i for i,s in enumerate(a)}
        rows=[]
        for s in b:
            row=[0]*len(a)
            for j in range(len(s)):
                t=s[:j]+s[j+1:]
                if t in idx:
                    row[idx[t]]=(-1)**j
            rows.append(row)
        maps.append(rc.matrix(len(b),len(a),rows))
    c=rc.cohomology(list(map(len,faces)),maps)
    expected=[int((j==0 and not neg) or (j==n and len(neg)==n+1)) for j in range(n+1)]
    if [d["betti"] for d in c["degrees"]]!=expected:
        raise ArithmeticError("monomial Cech cohomology mismatch")
    return {"schema":"projective-line-cech-monomial/v1","dimension":n,"twist":k,
            "exponents":exponents[:],"negative_indices":sorted(neg),
            "cover_intersections":[list(map(list,s)) for s in faces],
            "cohomology":c,"dimensions":expected}


def verify_monomial(n,k,exponents,c):
    try:
        return _same(c,monomial(n,k,exponents))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False


def line_cohomology(n,k):
    _params(n,k)
    h=[0]*(n+1)
    if k>=0:
        h[0]=comb(n+k,n)
    if k<=-n-1:
        h[n]=comb(-k-1,n)
    dual=[0]*(n+1)
    dual_k=-k-n-1
    if dual_k>=0:
        dual[0]=comb(n+dual_k,n)
    if dual_k<=-n-1:
        dual[n]=comb(-dual_k-1,n)
    chi=1
    for i in range(1,n+1):
        chi*=k+i
    from math import factorial
    chi//=factorial(n)
    if h!=dual[::-1] or sum((-1)**j*v for j,v in enumerate(h))!=chi:
        raise ArithmeticError("duality or Euler characteristic mismatch")
    return {"schema":"projective-line-cohomology/v1","dimension":n,"twist":k,
            "dimensions":h,"euler":chi,"serre_dual_twist":dual_k,
            "serre_dual_dimensions":dual,
            "scope":"standard affine-cover monomial Cech theorem on P^n"}


def verify_line(n,k,c):
    try:
        return _same(c,line_cohomology(n,k))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
