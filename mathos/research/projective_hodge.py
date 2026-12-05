"""Known cohomology-ring model for products of complex projective spaces.

Uses the standard presentation Q[h_1,...,h_r]/(h_i^(d_i+1)), with
h_i the hyperplane class of bidegree (1,1). This is a special known
family, not computation of Hodge structures of arbitrary varieties.
"""
from itertools import product
from mathos.research.rational_ideals import polynomial
from mathos.research.analytic_intervals import pack


def _dims(dimensions):
    if type(dimensions) is not list or any(type(d) is not int or d<0 for d in dimensions):
        raise ValueError("expected projective dimensions")
    return dimensions[:]


def hodge_numbers(dimensions):
    """Coefficients of the product of 1+t+...+t^d; off-diagonal zero."""
    h=[1]
    for d in _dims(dimensions):
        out=[0]*(len(h)+d)
        # Sliding window convolution by the all-ones polynomial.
        count=0
        for k in range(len(out)):
            if k<len(h):
                count+=h[k]
            if k-d-1>=0:
                count-=h[k-d-1]
            out[k]=count
        h=out
    return {"diagonal":h,"betti":[h[k//2] if k%2==0 else 0 for k in range(2*len(h)-1)],
            "euler":sum(h)}


def cycle_basis(dimensions,p):
    """Lazy monomial representatives: products of hyperplane cycle classes."""
    d=_dims(dimensions)
    if type(p) is not int or p<0:
        raise ValueError("invalid codimension")
    for exponents in product(*(range(i+1) for i in d)):
        if sum(exponents)==p:
            yield list(exponents)


def cycle_certificate(dimensions,p,terms):
    """Reduce a homogeneous degree-2p class to hyperplane monomials.

    Every surviving term is an explicitly represented rational linear
    combination of known algebraic cycle classes in this ring model.
    """
    d=_dims(dimensions)
    if type(p) is not int or p<0:
        raise ValueError("invalid codimension")
    q=polynomial(len(d),terms)
    if any(sum(m)!=p for m in q):
        raise ValueError("class is not homogeneous in the specified degree")
    return {"version":"projective-product-cycle/v1","dimensions":d,"codimension":p,
            "input":[[list(m),pack(c)] for m,c in sorted(q.items())],
            "cycles":[[list(m),pack(c)] for m,c in sorted(q.items())
                      if all(i<=j for i,j in zip(m,d))]}


def verify_cycles(dimensions,p,terms,certificate):
    try:
        return certificate==cycle_certificate(dimensions,p,terms)
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        return False
