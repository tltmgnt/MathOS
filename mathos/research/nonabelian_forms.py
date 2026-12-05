"""Exact GL(r,Q) polynomial matrix-valued forms on affine space.

The input is an r by r matrix of scalar polynomial form term lists, as
in polynomial_forms. Products preserve matrix order. Polynomial gauges
must have an explicitly supplied polynomial inverse on the entire base.
This is a trivial real/complexifiable bundle model, not general SU(r)
connections or a quantum Yang-Mills construction.
"""
from fractions import Fraction
from mathos.research import polynomial_forms as pf


def _read(n,r,k,rows):
    if (type(n) is not int or n<0 or type(k) is not int or k<0
            or type(r) is not int or r<1 or type(rows) is not list
            or len(rows)!=r or any(type(row) is not list or len(row)!=r for row in rows)):
        raise ValueError("invalid matrix form shape")
    return [[pf._read(n,k,a) for a in row] for row in rows]


def _zero(r):
    return [[{} for _ in range(r)] for _ in range(r)]


def _unit(n,r):
    return [[{((0,)*n,()):Fraction(1)} if i==j else {} for j in range(r)] for i in range(r)]


def _add(a,b,scale=1):
    return [[pf._add(x,y,scale) for x,y in zip(u,v)] for u,v in zip(a,b)]


def _scale(a,s):
    return [[{key:c*s for key,c in x.items() if c*s} for x in row] for row in a]


def _mul(a,b):
    r=len(a)
    out=_zero(r)
    for i in range(r):
        for k in range(r):
            if a[i][k]:
                for j in range(r):
                    out[i][j]=pf._add(out[i][j],pf._wedge(a[i][k],b[k][j]))
    return out


def _d(a):
    return [[pf._d(x) for x in row] for row in a]


def _trace(a):
    out={}
    for i,row in enumerate(a):
        out=pf._add(out,row[i])
    return out


def _record(a):
    return [[pf._record(x) for x in row] for row in a]


def _curvature(a):
    return _add(_d(a),_mul(a,a))


def _covariant(a,b,k):
    return _add(_add(_d(b),_mul(a,b)),_mul(b,a),-(-1)**k)


def _power(n,a,k):
    out=_unit(n,len(a))
    for _ in range(k):
        out=_mul(out,a)
    return out


def _degree(k):
    if type(k) is not int or k<0:
        raise ValueError("natural form degree required")
    return k


def connection(n,r,rows):
    a=_read(n,r,1,rows)
    f=_curvature(a)
    if _covariant(a,f,2)!=_zero(r):
        raise ArithmeticError("Bianchi identity failed")
    return {"schema":"matrix-connection/v1","dimension":n,"rank":r,
            "connection":_record(a),"curvature":_record(f),"bianchi":True}


def verify_connection(n,r,rows,c):
    try:
        return pf._same(c,connection(n,r,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def covariant(n,r,rows,k,form):
    a,b=_read(n,r,1,rows),_read(n,r,_degree(k),form)
    f=_curvature(a)
    db=_covariant(a,b,k)
    ddb=_covariant(a,db,k+1)
    if ddb!=_add(_mul(f,b),_mul(b,f),-1):
        raise ArithmeticError("covariant square identity failed")
    return {"schema":"matrix-covariant/v1","dimension":n,"rank":r,"degree":k,
            "connection":_record(a),"form":_record(b),"derivative":_record(db),
            "square":_record(ddb)}


def verify_covariant(n,r,rows,k,form,c):
    try:
        return pf._same(c,covariant(n,r,rows,k,form))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def gauge(n,r,rows,gauge_rows,inverse_rows):
    a,g,h=_read(n,r,1,rows),_read(n,r,0,gauge_rows),_read(n,r,0,inverse_rows)
    unit=_unit(n,r)
    if _mul(g,h)!=unit or _mul(h,g)!=unit:
        raise ValueError("supplied polynomial gauge is not two-sided invertible")
    b=_add(_mul(_mul(h,a),g),_mul(h,_d(g)))
    f=_curvature(a)
    fb=_curvature(b)
    if fb!=_mul(_mul(h,f),g) or _covariant(b,fb,2)!=_zero(r):
        raise ArithmeticError("gauge covariance failed")
    return {"schema":"matrix-gauge/v1","dimension":n,"rank":r,"connection":_record(a),
            "gauge":_record(g),"inverse":_record(h),"changed":_record(b),
            "curvature":_record(f),"changed_curvature":_record(fb)}


def verify_gauge(n,r,rows,gauge_rows,inverse_rows,c):
    try:
        return pf._same(c,gauge(n,r,rows,gauge_rows,inverse_rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _positive(k):
    if type(k) is not int or k<1:
        raise ValueError("positive invariant power required")
    return k


def chern_weil(n,r,rows,k):
    """Unnormalized invariant trace form tr(F^k) and explicit affine primitive.

    Normalization by powers of 2*pi*i and integrality are deliberately
    not asserted. On this trivial bundle all positive-degree trace
    classes vanish. The primitive is the radial contraction, not a
    general global Chern-Simons form.
    """
    _positive(k)
    a=_read(n,r,1,rows)
    f=_curvature(a)
    tr=_trace(_power(n,f,k)) if 2*k<=n else {}
    h=pf._h(tr)
    if pf._d(tr) or pf._d(h)!=tr:
        raise ArithmeticError("trace closedness or affine exactness failed")
    return {"schema":"matrix-trace-form/v1","dimension":n,"rank":r,"power":k,
            "connection":_record(a),"trace_form":pf._record(tr),"affine_primitive":pf._record(h)}


def verify_chern_weil(n,r,rows,k,c):
    try:
        return pf._same(c,chern_weil(n,r,rows,k))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def transgression(n,r,first,second,k):
    """Chern-Simons path identity for two polynomial connections.

    B=A1-A0 and F_t=F0+t D0 B+t^2 B^2. Compute the t-polynomial
    k*tr(B F_t^(k-1)) and integrate exactly over [0,1].
    """
    _positive(k)
    a,b=_read(n,r,1,first),_read(n,r,1,second)
    f0,f1=_curvature(a),_curvature(b)
    delta=_add(b,a,-1)
    primitive={}
    if 2*k-1<=n:
        coeff=[f0,_covariant(a,delta,1),_mul(delta,delta)]
        powers=[_unit(n,r)]
        for _ in range(k-1):
            out=[_zero(r) for _ in range(len(powers)+2)]
            for i,x in enumerate(powers):
                for j,y in enumerate(coeff):
                    out[i+j]=_add(out[i+j],_mul(x,y))
            powers=out
        for i,x in enumerate(powers):
            primitive=pf._add(primitive,_trace(_mul(delta,x)),Fraction(k,i+1))
    p0=_trace(_power(n,f0,k)) if 2*k<=n else {}
    p1=_trace(_power(n,f1,k)) if 2*k<=n else {}
    if pf._d(primitive)!=pf._add(p1,p0,-1):
        raise ArithmeticError("Chern-Simons transgression failed")
    return {"schema":"matrix-trace-transgression/v1","dimension":n,"rank":r,"power":k,
            "first":_record(a),"second":_record(b),"trace_first":pf._record(p0),
            "trace_second":pf._record(p1),"transgression":pf._record(primitive)}


def verify_transgression(n,r,first,second,k,c):
    try:
        return pf._same(c,transgression(n,r,first,second,k))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
