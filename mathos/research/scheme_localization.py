"""Affine principal opens, saturation and projective chart presentations.

The existing verified lex Groebner engine supplies elimination.
These are exact coordinate-ring presentations, not a general scheme
isomorphism or geometric smoothness decision procedure.
"""
from fractions import Fraction as Q
from mathos.research import rational_ideals as ri
from mathos.research.polynomial_forms import _same


def _terms(p):
    return [[list(m),c] for m,c in p.items()]


def principal_open(n,generators,denominator):
    if type(n) is not int or not 1<=n<=6 or type(generators) is not list:
        raise ValueError("1..6 variables and generator list required")
    gs=[ri.polynomial(n,g) for g in generators]
    f=ri.polynomial(n,denominator)
    # Put auxiliary t first, so lex elimination removes t.
    lifted=[{(0,)+m:c for m,c in g.items()} for g in gs]
    relation={(1,)+m:c for m,c in f.items()}
    relation[(0,)*(n+1)]=Q(-1)
    presentation=list(map(_terms,lifted+[relation]))
    cert=ri.groebner(n+1,presentation)
    basis=ri._verified_basis(n+1,presentation,cert)
    sat=[{m[1:]:c for m,c in g.items()} for g in basis if all(m[0]==0 for m in g)]
    return {"schema":"principal-open-localization/v1","variables":n,
            "denominator":ri._serialize(f),"localization_basis":cert,
            "saturation_basis":[ri._serialize(g) for g in sat],
            "empty_open":any(set(g)=={(0,)*(n+1)} for g in basis),
            "scope":"Q[x,t]/(I,t*f-1); contraction equals I:f^infinity"}


def verify_open(n,generators,denominator,c):
    try:
        return _same(c,principal_open(n,generators,denominator))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False


def projective_chart(n,generators,index):
    """Proj of a homogeneous ideal in n+1 variables on x_index != 0."""
    if type(n) is not int or not 1<=n<=5 or type(index) is not int or not 0<=index<=n or type(generators) is not list:
        raise ValueError("projective dimension 1..5 and valid chart required")
    gs=[ri.polynomial(n+1,g) for g in generators]
    if any(len({sum(m) for m in g})>1 for g in gs):
        raise ValueError("homogeneous generators required")
    chart=[ri.polynomial(n,[[m[:index]+m[index+1:],c] for m,c in g.items()]) for g in gs]
    rows=list(map(_terms,chart))
    cert=ri.groebner(n,rows)
    basis=ri._verified_basis(n,rows,cert)
    return {"schema":"projective-standard-chart/v1","ambient_dimension":n,
            "chart_index":index,"coordinate_indices":[j for j in range(n+1) if j!=index],
            "dehomogenized_generators":list(map(ri._serialize,chart)),
            "basis":cert,"empty_chart":any(set(g)=={(0,)*n} for g in basis)}


def verify_chart(n,generators,index,c):
    try:
        return _same(c,projective_chart(n,generators,index))
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError):
        return False
