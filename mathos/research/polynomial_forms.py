"""Exact polynomial differential forms on affine Q^n (also real affine space).

Terms are [exponents, increasing wedge indices, rational coefficient].
Exterior calculus and radial contraction use sparse exact arithmetic.
The positive-degree algebraic de Rham acyclicity certificate is scoped
to affine polynomial forms over characteristic zero.
"""
import json
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def _read(n,k,terms):
    if type(n) is not int or n<0 or type(k) is not int or k<0 or type(terms) is not list:
        raise ValueError("invalid dimension, degree or terms")
    out={}
    for t in terms:
        if type(t) is not list or len(t)!=3:
            raise ValueError("invalid form term")
        e,w,c=t
        if (type(e) is not list or len(e)!=n or any(type(i) is not int or i<0 for i in e)
                or type(w) is not list or len(w)!=k or any(type(i) is not int or not 0<=i<n for i in w)
                or w!=sorted(set(w))):
            raise ValueError("invalid exponent or wedge basis")
        key=(tuple(e),tuple(w))
        out[key]=out.get(key,Fraction(0))+rational(c)
    return {key:c for key,c in out.items() if c}


def _record(a):
    return [[list(e),list(w),pack(c)] for (e,w),c in sorted(a.items())]


def _insert(out,key,c):
    out[key]=out.get(key,Fraction(0))+c
    if not out[key]:
        del out[key]


def _add(a,b,scale=1):
    out=a.copy()
    for key,c in b.items():
        _insert(out,key,scale*c)
    return out


def _d(a):
    out={}
    for (e,w),c in a.items():
        for j,power in enumerate(e):
            if not power or j in w:
                continue
            f=list(e)
            f[j]-=1
            sign=(-1)**sum(i<j for i in w)
            _insert(out,(tuple(f),tuple(sorted((j,*w)))),sign*power*c)
    return out


def _wedge(a,b):
    out={}
    for (e,w),c in a.items():
        for (f,z),q in b.items():
            if set(w)&set(z):
                continue
            sign=(-1)**sum(i>j for i in w for j in z)
            _insert(out,(tuple(i+j for i,j in zip(e,f)),tuple(sorted(w+z))),sign*c*q)
    return out


def _h(a):
    """Radial homotopy operator i_E/(polynomial_degree+form_degree)."""
    out={}
    for (e,w),c in a.items():
        weight=sum(e)+len(w)
        if not w:
            continue
        for j,i in enumerate(w):
            f=list(e)
            f[i]+=1
            _insert(out,(tuple(f),w[:j]+w[j+1:]),(-1)**j*c/weight)
    return out


def exterior(n,k,terms):
    a=_read(n,k,terms)
    da=_d(a)
    if _d(da):
        raise ArithmeticError("d squared does not vanish")
    return {"schema":"polynomial-exterior/v1","dimension":n,"degree":k,
            "form":_record(a),"derivative":_record(da),"closed":not da}


def verify_exterior(n,k,terms,c):
    try:
        return _same(c,exterior(n,k,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def wedge(n,k,l,left,right):
    a,b=_read(n,k,left),_read(n,l,right)
    ab=_wedge(a,b)
    rhs=_add(_wedge(_d(a),b),_wedge(a,_d(b)),(-1)**k)
    if _d(ab)!=rhs or ab!={key:(-1)**(k*l)*c for key,c in _wedge(b,a).items()}:
        raise ArithmeticError("graded calculus identity failed")
    return {"schema":"polynomial-wedge/v1","dimension":n,"degrees":[k,l],
            "left":_record(a),"right":_record(b),"product":_record(ab),
            "derivative":_record(rhs)}


def verify_wedge(n,k,l,left,right,c):
    try:
        return _same(c,wedge(n,k,l,left,right))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def affine_homotopy(n,k,terms):
    """Verify d h + h d = id minus evaluation at origin in degree zero."""
    a=_read(n,k,terms)
    h=_h(a)
    rhs=_add(_d(h),_h(_d(a)))
    constant={key:c for key,c in a.items() if not key[1] and not any(key[0])}
    if rhs!=_add(a,constant,-1):
        raise ArithmeticError("radial homotopy identity failed")
    return {"schema":"affine-polynomial-de-rham/v1","dimension":n,"degree":k,
            "form":_record(a),"closed":not _d(a),"homotopy":_record(h),
            "constant":_record(constant),"exact_positive_degree":k>0 and not _d(a)}


def verify_affine(n,k,terms,c):
    try:
        return _same(c,affine_homotopy(n,k,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def abelian_connection(n,connection,gauge_potential):
    """A polynomial real additive connection A on a trivial affine bundle.

    A transforms to A+d phi. F=dA is unchanged and dF=0. This is not
    an SU(n) continuum connection, nor a quantized Chern class.
    """
    a,b=_read(n,1,connection),_read(n,0,gauge_potential)
    changed=_add(a,_d(b))
    f=_d(a)
    if _d(changed)!=f or _d(f):
        raise ArithmeticError("abelian gauge/Bianchi identity failed")
    return {"schema":"affine-abelian-connection/v1","dimension":n,
            "connection":_record(a),"gauge_potential":_record(b),
            "changed":_record(changed),"curvature":_record(f)}


def verify_connection(n,connection,gauge_potential,c):
    try:
        return _same(c,abelian_connection(n,connection,gauge_potential))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
