"""Global algebraic de Rham computation on split algebraic tori.

Terms [Laurent exponents, ascending log-form indices, rational coefficient]
represent z^m dlog(z_i1) wedge ... . The zero Laurent mode is the
cohomology class. Over C the normalized periods on coordinate real
tori give the same coefficients after dividing by (2*pi*i)^degree.
This uses the classical comparison for this explicit family, not a
general algebraic de Rham or etale comparison engine.
"""
from fractions import Fraction
from itertools import combinations
from mathos.research.analytic_intervals import rational
from mathos.research import polynomial_forms as pf


def _nat(n):
    if type(n) is not int or n<0:
        raise ValueError("natural number required")
    return n


def _read(n,k,terms):
    _nat(n)
    _nat(k)
    if type(terms) is not list:
        raise ValueError("expected terms")
    out={}
    for row in terms:
        if type(row) is not list or len(row)!=3:
            raise ValueError("invalid log-form term")
        e,w,c=row
        if (type(e) is not list or len(e)!=n or any(type(x) is not int for x in e)
                or type(w) is not list or len(w)!=k or any(type(i) is not int or not 0<=i<n for i in w)
                or w!=sorted(set(w))):
            raise ValueError("invalid Laurent exponent or wedge basis")
        pf._insert(out,(tuple(e),tuple(w)),rational(c))
    return out


def _d(a):
    out={}
    for (e,w),c in a.items():
        for j,m in enumerate(e):
            if m and j not in w:
                pf._insert(out,(e,tuple(sorted((j,*w)))),(-1)**sum(i<j for i in w)*m*c)
    return out


def _h(a):
    out={}
    for (e,w),c in a.items():
        norm=sum(i*i for i in e)
        if norm:
            for j,i in enumerate(w):
                if e[i]:
                    pf._insert(out,(e,w[:j]+w[j+1:]),(-1)**j*c*e[i]/norm)
    return out


def _harmonic(a):
    return {key:c for key,c in a.items() if not any(key[0])}


def _contract(a):
    h,z=_h(a),_harmonic(a)
    if _d(_d(a)) or pf._add(_d(h),_h(_d(a)))!=pf._add(a,z,-1):
        raise ArithmeticError("Laurent contraction identity failed")
    return h,z


def comparison(n,k,terms):
    """Cohomology and normalized coordinate periods for closed log forms.

    On a coordinate k-torus with other coordinates 1, every exact
    summand integrates to zero, and the log basis has period (2*pi*i)^k.
    No period claim is returned for a nonclosed form.
    """
    a=_read(n,k,terms)
    h,z=_contract(a)
    closed=not _d(a)
    from math import comb
    result={"schema":"split-torus-de-rham/v1","dimension":n,"degree":k,
            "form":pf._record(a),"derivative":pf._record(_d(a)),"homotopy":pf._record(h),
            "zero_mode":pf._record(z),"closed":closed,"betti":comb(n,k) if k<=n else 0}
    if closed:
        result["exact"]=not z
        result["normalized_periods"]=pf._record(z)
        result["period_factor"]="(2*pi*i)^degree"
    return result


def verify_comparison(n,k,terms,c):
    try:
        return pf._same(c,comparison(n,k,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def cup(n,k,l,first,second):
    a,b=_read(n,k,first),_read(n,l,second)
    if _d(a) or _d(b):
        raise ValueError("class multiplication requires two closed forms")
    ab=pf._wedge(a,b)
    h,z=_contract(ab)
    if _d(ab) or z!=pf._wedge(_harmonic(a),_harmonic(b)):
        raise ArithmeticError("cohomology ring comparison failed")
    return {"schema":"split-torus-cup/v1","dimension":n,"degrees":[k,l],
            "first":pf._record(a),"second":pf._record(b),"product":pf._record(ab),
            "primitive":pf._record(h),"class_product":pf._record(z)}


def verify_cup(n,k,l,first,second,c):
    try:
        return pf._same(c,cup(n,k,l,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _matrix(n,m,rows):
    _nat(n)
    _nat(m)
    if (type(rows) is not list or len(rows)!=m
            or any(type(r) is not list or len(r)!=n or any(type(x) is not int for x in r) for r in rows)):
        raise ValueError("integer m by n exponent matrix required")
    return rows


def _pull(n,rows,a):
    out={}
    zero=(0,)*n
    for (e,w),c in a.items():
        exponent=tuple(sum(e[j]*rows[j][i] for j in range(len(rows))) for i in range(n))
        b={(zero,()):Fraction(1)}
        for j in w:
            b=pf._wedge(b,{(zero,(i,)):Fraction(v) for i,v in enumerate(rows[j]) if v})
        for (_,v),q in b.items():
            pf._insert(out,(exponent,v),c*q)
    return out


def pullback(n,m,rows,k,terms):
    """Pull back under (Gm)^n -> (Gm)^m, z_j=prod_i x_i^rows[j][i].

    The map commutes with d, and for closed forms induces the exterior
    power of the integer exponent map on normalized period classes.
    """
    A=_matrix(n,m,rows)
    a=_read(m,k,terms)
    b=_pull(n,A,a)
    if _d(b)!=_pull(n,A,_d(a)):
        raise ArithmeticError("monomial pullback not a chain map")
    h,z=_contract(b)
    closed=not _d(a)
    result={"schema":"split-torus-pullback/v1","source_dimension":n,"target_dimension":m,
            "matrix":[r[:] for r in A],"degree":k,"form":pf._record(a),
            "pullback":pf._record(b),"closed":closed,"homotopy":pf._record(h)}
    if closed:
        if z!=_pull(n,A,_harmonic(a)):
            raise ArithmeticError("normalized period transport mismatch")
        result["source_class"]=pf._record(z)
        result["target_class"]=pf._record(_harmonic(a))
    return result


def verify_pullback(n,m,rows,k,terms,c):
    try:
        return pf._same(c,pullback(n,m,rows,k,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
