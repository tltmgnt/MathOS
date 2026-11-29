"""Compact SU(2)/SU(3) heat-kernel character and spectral certificates.

Casimir normalization is C2(j)=j(j+2)/4 and C2(p,q)=(p^2+pq+q^2+3p+3q)/3.
The heat generator is chosen so the sector multiplier is exp(-t C2).
Classical compact-group heat kernel positivity, Peter-Weyl and
Casimir formulas are stated dependencies, not Lean refinements.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.polynomial_forms import _same
from mathos.research import compact_haar_characters as hc


def _casimir(n,k):
    if n==2:
        return Fraction(k*(k+2),4)
    p,q=k
    return Fraction(p*p+p*q+q*q+3*p+3*q,3)


def _bits(bits):
    if type(bits) is not int or not 1<=bits<=256:
        raise ValueError("precision 1..256 required")


def _time(t):
    t=rational(t)
    if t<=0:
        raise ValueError("positive heat time required")
    return t


def _exp(t,bits):
    _bits(bits)
    g=Grid(bits)
    return g.exp(g.box(t))


def sector(n,label,time,bits=48):
    hc._group(n)
    k=hc._label(n,label)
    t=_time(time)
    c=_casimir(n,k)
    d=hc._dim(n,k)
    return {"schema":"compact-heat-sector/v1","group":n,"label":label,
            "time":pack(t),"casimir":pack(c),"dimension":d,"multiplicity":d*d,
            "multiplier_interval":list(map(pack,_exp(-t*c,bits))),"bits":bits}


def verify_sector(n,label,time,bits,c):
    try:
        return _same(c,sector(n,label,time,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _labels(n,l):
    return [l] if n==2 else [(p,l-p) for p in range(l+1)]


def trace(n,time,retained,bits=48):
    """Retain shells l<N, l=j or p+q. Sum d_pi^2 exp(-t C2).
    Both groups satisfy C2>=l^2/4 and shell sum d_pi^2<=(l+1)^7.
    For l>=N the majorant ratio is <= ((N+2)/(N+1))^7
    / (1+t(2N+1)/4). If not <1 the certificate is inconclusive.
    The tail controls both trace and uniform character-series error.
    """
    hc._group(n)
    t=_time(time)
    _bits(bits)
    if type(retained) is not int or not 1<=retained<=1000:
        raise ValueError("retained shells 1..1000 required")
    N=retained
    q=Fraction(N+2,N+1)**7/(1+t*Fraction(2*N+1,4))
    record={"schema":"compact-heat-trace/v1","group":n,"time":pack(t),
            "retained_shells":N,"bits":bits,"ratio_upper":pack(q)}
    if q>=1:
        return dict(record,status="inconclusive",trace_interval=None,tail_upper=None)
    g=Grid(bits)
    partial=g.box(0)
    for l in range(N):
        for k in _labels(n,l):
            partial=g.add(partial,g.scale_by(g.exp(g.box(-t*_casimir(n,k))),hc._dim(n,k)**2))
    first=(N+1)**7*g.exp(g.box(-t*Fraction(N*N,4)))[1]
    tail=first/(1-q)
    return dict(record,status="enclosed",partial=list(map(pack,partial)),
                tail_upper=pack(tail),trace_interval=[pack(partial[0]),pack(partial[1]+tail)])


def verify_trace(n,time,retained,bits,c):
    try:
        return _same(c,trace(n,time,retained,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def concentration(n,time,epsilon):
    """Normalized fundamental trace defect is nonnegative and
    E[1-Re tr(U)/n]=1-exp(-t Cfund)<=t Cfund.
    Markov gives P(defect>=epsilon)<=min(1,t Cfund/epsilon).
    This measures concentration near the identity, not 4D tightness.
    """
    hc._group(n)
    t,e=_time(time),rational(epsilon)
    if e<=0:
        raise ValueError("positive defect threshold required")
    c=_casimir(n,1 if n==2 else (1,0))
    return {"schema":"compact-heat-concentration/v1","group":n,"time":pack(t),
            "threshold":pack(e),"fundamental_casimir":pack(c),
            "expected_defect_upper":pack(t*c),"probability_upper":pack(min(1,t*c/e))}


def verify_concentration(n,time,epsilon,c):
    try:
        return _same(c,concentration(n,time,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def semigroup(n,label,times,bits=48):
    hc._group(n)
    k=hc._label(n,label)
    _bits(bits)
    if type(times) is not list or not times:
        raise ValueError("nonempty positive heat time list required")
    ts=list(map(_time,times))
    c=_casimir(n,k)
    g=Grid(bits)
    product=g.box(1)
    for t in ts:
        product=g.mul(product,g.exp(g.box(-t*c)))
    total=g.exp(g.box(-sum(ts)*c))
    lo,hi=max(product[0],total[0]),min(product[1],total[1])
    if lo>hi:
        raise ArithmeticError("semigroup enclosures disagree")
    return {"schema":"compact-heat-semigroup/v1","group":n,"label":label,
            "times":list(map(pack,ts)),"total_time":pack(sum(ts)),
            "product_interval":list(map(pack,product)),"combined_interval":list(map(pack,total)),
            "intersection":list(map(pack,(lo,hi))),"bits":bits}


def verify_semigroup(n,label,times,bits,c):
    try:
        return _same(c,semigroup(n,label,times,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
