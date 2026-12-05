"""Finite Weil-type spectral test and actual third Li coefficient.

Exponential-polynomial tests here are finite spectral algebra benchmarks,
not an admissible all-zero Weil test class. No infinite sum or RH
conclusion is inferred. Third Li uses actual theta Mellin integrals.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import completed_xi as cx


def _mul(a,b):
    return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]


def _pow(a,n):
    if n<0:
        d=a[0]*a[0]+a[1]*a[1]
        a=(a[0]/d,-a[1]/d)
        n=-n
    out=(Q(1),Q(0))
    while n:
        if n&1:
            out=_mul(out,a)
        a=_mul(a,a)
        n//=2
    return out


def finite_weil(coefficients,sectors):
    """For real polynomial F and synthetic exp(z)=q*u, |u|=1,
    compute Re(F(exp(z))*F(exp(-z))). On the line q=1 this
    is exactly |F(u)|^2. Each row has positive weight; the
    real part represents averaging conjugate terms.
    """
    if type(coefficients) is not list or not 1<=len(coefficients)<=128:
        raise ValueError("1..128 polynomial coefficients required")
    cs=list(map(rational,coefficients))
    if type(sectors) is not list or len(sectors)>1024:
        raise ValueError("at most 1024 spectral sectors required")
    total=Q(0)
    rows=[]
    for row in sectors:
        if type(row) is not list or len(row)!=4:
            raise ValueError("expected [radial factor,cos,sin,weight]")
        q,x,y,w=map(rational,row)
        if q<=0 or w<=0 or x*x+y*y!=1:
            raise ValueError("positive radial factor/weight and exact unit phase required")
        def evaluate(z):
            a,b=Q(0),Q(0)
            for c in reversed(cs):
                a,b=_mul((a,b),z)
                a+=c
            return a,b
        z=(q*x,q*y)
        f=evaluate(z)
        g=evaluate((x/q,-y/q))
        v=_mul(f,g)[0]
        if q==1 and v!=f[0]*f[0]+f[1]*f[1]:
            raise ArithmeticError("unit-circle square identity failed")
        rows.append({"sector":list(map(pack,(q,x,y,w))),"contribution":pack(w*v)})
        total+=w*v
    return {"schema":"finite-weil-type-form/v1","coefficients":list(map(pack,cs)),
            "sectors":rows,"quadratic_value":pack(total),
            "all_supplied_sectors_on_unit_circle":all(rational(row[0])==1 for row in sectors),
            "actual_zeta_spectrum_verified":False,"global_weil_positivity_verified":False}


def verify_weil(coefficients,sectors,c):
    try:
        return _same(c,finite_weil(coefficients,sectors))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def third_li(step="1/10",terms=3,end=12,degree=24,bits=80):
    """lambda3=3L1+6L2+3L3, where Lk are the first log-xi Taylor
    coefficients at s=1. On [0,2], |I'''|, |I''''| <= 1
    by log(x)<=x, psi(x)<=(10/9)exp(-3x) and gamma integrals.
    """
    h=rational(step)
    if not 0<h<=1:
        raise ValueError("difference step in (0,1] required")
    records=[cx.xi(s,0,terms,end,degree,bits) for s in (1-h,Q(1),1+h)]
    g=Grid(bits)
    a,b,c=[tuple(map(unpack,x["integral_box"][0])) for x in records]
    d=g.widen(g.scale_by(g.sub(c,a),1/(2*h)),h*h/6)
    dd=g.widen(g.scale_by(g.sub(g.add(a,c),g.scale_by(b,2)),1/(h*h)),h*h/12)
    A=b
    B=g.add(b,d)
    C=g.add(d,g.scale_by(dd,Q(1,2)))
    L1=A
    L2=g.sub(B,g.scale_by(g.square(A),Q(1,2)))
    L3=g.add(g.sub(C,g.mul(A,B)),g.scale_by(g.mul(g.square(A),A),Q(1,3)))
    value=g.add(g.add(g.scale_by(L1,3),g.scale_by(L2,6)),g.scale_by(L3,3))
    return {"schema":"actual-third-li-coefficient/v1","step":pack(h),"integrals":records,
            "first_derivative":list(map(pack,d)),"second_derivative":list(map(pack,dd)),
            "lambda_three_interval":list(map(pack,value)),
            "status":"strictly_positive" if value[0]>0 else "inconclusive",
            "all_index_positivity_verified":False}


def verify_third_li(step,terms,end,degree,bits,c):
    try:
        return _same(c,third_li(step,terms,end,degree,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
