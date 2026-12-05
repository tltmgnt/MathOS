"""Actual first Li coefficient enclosure and finite spectral determinant models.

The identity lambda_1=1+gamma/2-log(4*pi)/2 is classical.
No finite prefix or synthetic spectral determinant implies RH.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import zeta_rectangles as zr


def _atan(g,x):
    total=Fraction(0)
    term=x
    k=0
    while True:
        total+=term/(2*k+1)
        k+=1
        term*=-x*x
        nxt=term/(2*k+1)
        if abs(nxt)<=g.eps:
            return g.box(min(total,total+nxt),max(total,total+nxt))


def _pi(g):
    # Machin's formula with alternating-series enclosures.
    return g.sub(g.scale_by(_atan(g,Fraction(1,5)),16),
                 g.scale_by(_atan(g,Fraction(1,239)),4))


def _log(g,x):
    return g.sub(g.log_int(x.numerator),g.log_int(x.denominator))


def first_li(terms=128,bits=48):
    zr._params(terms,bits)
    g=Grid(bits)
    H=sum((Fraction(1,n) for n in range(1,terms+1)),Fraction(0))
    L=g.log_int(terms)
    gamma=g.box(H-L[1]-Fraction(1,terms),H-L[0])
    pi=_pi(g)
    log4pi=( _log(g,4*pi[0])[0], _log(g,4*pi[1])[1])
    value=g.add(g.box(1),g.scale_by(g.sub(gamma,log4pi),Fraction(1,2)))
    return {"schema":"actual-first-li-coefficient/v1","terms":terms,"bits":bits,
            "euler_constant_interval":list(map(pack,gamma)),"pi_interval":list(map(pack,pi)),
            "lambda_one_interval":list(map(pack,value)),
            "status":"strictly_positive" if value[0]>0 else "inconclusive",
            "all_index_positivity_verified":False}


def verify_first_li(terms,bits,c):
    try:
        return _same(c,first_li(terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def determinant(ordinates):
    """Synthetic determinant in z=s-1/2: prod_j(z^2+gamma_j^2).
    Repeated positive rational ordinates encode multiplicities.
    This constructs an even polynomial, not Riemann xi.
    """
    if type(ordinates) is not list or len(ordinates)>256:
        raise ValueError("at most 256 ordinates required")
    xs=list(map(rational,ordinates))
    if any(x<=0 for x in xs):
        raise ValueError("positive ordinates required")
    a=[Fraction(1)]
    for x in xs:
        b=[Fraction(0)]*(len(a)+2)
        for j,v in enumerate(a):
            b[j]+=v*x*x
            b[j+2]+=v
        a=b
    return {"schema":"synthetic-spectral-determinant/v1","ordinates":list(map(pack,xs)),
            "coefficients_ascending":list(map(pack,a)),"degree":2*len(xs),
            "even":True,"xi_correspondence_verified":False}


def verify_determinant(ordinates,c):
    try:
        return _same(c,determinant(ordinates))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
