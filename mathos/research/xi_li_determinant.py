"""Actual second Li coefficient and a convergent synthetic determinant.

The second Li coefficient is obtained from differentiated theta Mellin
integrals, not from a supplied list of critical-line zeros. The infinite
determinant is a separate trace-class diagonal model.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import completed_xi as cx
from mathos.research.zeta_rectangles import _mul,_add,_scale


def second_li(step="1/100",terms=2,end=8,degree=20,bits=80):
    """Write xi(s)=1/2+s(s-1)I(s)/2.
    lambda2=4 I(1)+2 I'(1)-I(1)^2. On 0<=s<=2,
    |I'''(s)| <= (10/9)*(1/4)*integral_0^infty x^3 exp(-3x) dx <1.
    Centered derivative error <=h^2/6, with interval arithmetic.
    """
    h=rational(step)
    if not 0<h<=1:
        raise ValueError("difference step in (0,1] required")
    g=Grid(bits)
    records=[cx.xi(s,0,terms,end,degree,bits) for s in (1-h,Q(1),1+h)]
    a,b,c=[tuple(map(unpack,x["integral_box"][0])) for x in records]
    derivative=g.widen(g.scale_by(g.sub(c,a),1/(2*h)),h*h/6)
    result=g.sub(g.add(g.scale_by(b,4),g.scale_by(derivative,2)),g.square(b))
    return {"schema":"actual-second-li-coefficient/v1","step":pack(h),
            "integrals":records,"derivative_interval":list(map(pack,derivative)),
            "lambda_two_interval":list(map(pack,result)),
            "status":"strictly_positive" if result[0]>0 else "inconclusive",
            "all_index_positivity_verified":False}


def verify_second_li(step,terms,end,degree,bits,c):
    try:
        return _same(c,second_li(step,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def determinant(real,imag,retained,bits=64):
    """Fredholm determinant of I+z^2 A, A diag(j^-2), j>=1.
    The trace-class tail sum <=1/N yields
    |D-D_N| <= exp(2|z|^2)*(exp(|z|^2/N)-1).
    All zeros are synthetic: z=+/- i j.
    """
    x,y=map(rational,(real,imag))
    if type(retained) is not int or not 1<=retained<=10000 or type(bits) is not int or not 24<=bits<=256:
        raise ValueError("retained 1..10000 and precision 24..256 required")
    if x*x+y*y>64:
        raise ValueError("supported determinant disk |z|<=8")
    g=Grid(bits)
    z=(g.box(x),g.box(y))
    zz=_mul(g,z,z)
    one=(g.box(1),g.box(0))
    partial=one
    for j in range(1,retained+1):
        partial=_mul(g,partial,_add(g,one,_scale(g,zz,Q(1,j*j))))
    u=x*x+y*y
    err=g.exp(g.box(2*u))[1]*(g.exp(g.box(u/retained))[1]-1)
    result=tuple(g.widen(a,err) for a in partial)
    from mathos.research.analytic_intervals import pack_box
    return {"schema":"trace-class-diagonal-determinant/v1","z":list(map(pack,(x,y))),
            "retained":retained,"bits":bits,"trace_tail_upper":pack(Q(1,retained)),
            "partial":pack_box(partial),"determinant_box":pack_box(result),
            "absolute_tail_upper":pack(err),"xi_correspondence_verified":False}


def verify_determinant(real,imag,retained,bits,c):
    try:
        return _same(c,determinant(real,imag,retained,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
