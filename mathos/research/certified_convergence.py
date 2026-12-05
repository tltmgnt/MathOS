"""Exact moduli for selected rational sequences and uniformly convergent series.

All indices start at zero. Certificates use analytic majorants valid for
every later index, not a finite sampling window. Their mathematical
justification is documented separately; Python replay is not Lean proof.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack


def _index(n):
    if type(n) is not int or n<0:
        raise ValueError("nonnegative index required")
    return n


def _positive(x):
    x=rational(x)
    if x<=0:
        raise ValueError("positive tolerance required")
    return x


def _parameters(spec):
    if type(spec) is not dict:
        raise ValueError("invalid sequence")
    kind=spec.get("kind")
    if kind=="geometric" and set(spec)=={"kind","amplitude","ratio","limit"}:
        a,r,l=(rational(spec[k]) for k in ("amplitude","ratio","limit"))
        if abs(r)>=1:
            raise ValueError("geometric contraction required")
        return kind,a,r,l
    if kind=="reciprocal" and set(spec)=={"kind","amplitude","power","limit"}:
        p=spec["power"]
        if type(p) is not int or p<1:
            raise ValueError("positive integer power required")
        return kind,rational(spec["amplitude"]),p,rational(spec["limit"])
    raise ValueError("unknown sequence family")


def _bound(kind,a,r,n):
    return abs(a)*abs(r)**n if kind=="geometric" else abs(a)/((n+1)**r)


def value(spec,n):
    kind,a,r,l=_parameters(spec)
    _index(n)
    return l+(a*r**n if kind=="geometric" else a/((n+1)**r))


def _threshold(bound,eps):
    """Find minimal N with a decreasing exact bound strictly below eps."""
    if bound(0)<eps:
        return 0
    lo,hi=0,1
    while bound(hi)>=eps:
        lo,hi=hi,2*hi
    while hi-lo>1:
        mid=(lo+hi)//2
        if bound(mid)<eps:
            hi=mid
        else:
            lo=mid
    return hi


def _sequence_record(kind,a,r,l):
    return {"kind":kind,"amplitude":pack(a),"limit":pack(l),
            **({"ratio":pack(r)} if kind=="geometric" else {"power":r})}


def modulus(spec,epsilon,*,cauchy=False):
    """Produce an epsilon-N modulus for convergence or the Cauchy condition."""
    kind,a,r,l=_parameters(spec)
    eps=_positive(epsilon)
    if type(cauchy) is not bool:
        raise ValueError("invalid Cauchy flag")
    b=lambda n:_bound(kind,a,r,n)*(2 if cauchy else 1)
    n=_threshold(b,eps)
    return {"version":"rational-modulus/v1","sequence":_sequence_record(kind,a,r,l),
            "epsilon":pack(eps),"cauchy":cauchy,"index":n,"bound":pack(b(n))}


def verify_modulus(spec,epsilon,c,*,cauchy=False):
    try:
        kind,a,r,l=_parameters(spec)
        eps=_positive(epsilon)
        if (type(cauchy) is not bool or type(c) is not dict or
                set(c)!={"version","sequence","epsilon","cauchy","index","bound"} or
                c["version"]!="rational-modulus/v1" or c["sequence"]!=_sequence_record(kind,a,r,l)
                or c["epsilon"]!=pack(eps) or c["cauchy"] is not cauchy):
            return False
        n=_index(c["index"])
        b=lambda i:_bound(kind,a,r,i)*(2 if cauchy else 1)
        return c["bound"]==pack(b(n)) and b(n)<eps and (n==0 or b(n-1)>=eps)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _series(spec):
    if type(spec) is not dict:
        raise ValueError("invalid series")
    kind=spec.get("kind")
    if kind=="geometric" and set(spec)=={"kind","amplitude","ratio"}:
        a,r=rational(spec["amplitude"]),rational(spec["ratio"])
        if abs(r)>=1:
            raise ValueError("absolute contraction required")
        return kind,a,r
    if kind=="p_series" and set(spec)=={"kind","amplitude","power"}:
        p=spec["power"]
        if type(p) is not int or p<2:
            raise ValueError("integer exponent greater than one required")
        return kind,rational(spec["amplitude"]),p
    raise ValueError("unknown series family")


def _tail(kind,a,r,n):
    if kind=="geometric":
        return abs(a)*abs(r)**n/(1-abs(r))
    # sum_{j=n+1}^infty j^-p <= integral_n^infty x^-p dx.
    # At n=0 isolate the first term and integrate from 1.
    return abs(a)*(1+Fraction(1,r-1)) if n==0 else abs(a)/((r-1)*n**(r-1))


def _series_record(kind,a,r):
    return {"kind":kind,"amplitude":pack(a),
            **({"ratio":pack(r)} if kind=="geometric" else {"power":r})}


def series_modulus(spec,epsilon):
    """Absolute tail below epsilon, after N terms; all later tails bounded."""
    kind,a,r=_series(spec)
    eps=_positive(epsilon)
    n=_threshold(lambda i:_tail(kind,a,r,i),eps)
    return {"version":"absolute-tail/v1","series":_series_record(kind,a,r),
            "epsilon":pack(eps),"terms":n,"tail":pack(_tail(kind,a,r,n))}


def verify_series_modulus(spec,epsilon,c):
    try:
        kind,a,r=_series(spec)
        eps=_positive(epsilon)
        if (type(c) is not dict or set(c)!={"version","series","epsilon","terms","tail"}
                or c["version"]!="absolute-tail/v1" or c["series"]!=_series_record(kind,a,r)
                or c["epsilon"]!=pack(eps)):
            return False
        n=_index(c["terms"])
        return (c["tail"]==pack(_tail(kind,a,r,n)) and _tail(kind,a,r,n)<eps
                and (n==0 or _tail(kind,a,r,n-1)>=eps))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def enclose_series(spec,terms):
    """Enclose the full sum using a finite partial sum and absolute tail."""
    kind,a,r=_series(spec)
    n=_index(terms)
    tail=_tail(kind,a,r,n)
    if kind=="geometric":
        partial=a*(1-r**n)/(1-r)
        exact=a/(1-r)
        lo,hi=partial-tail,partial+tail
        if not lo<=exact<=hi:
            raise ArithmeticError("geometric enclosure invariant")
    else:
        partial=sum((a/j**r for j in range(1,n+1)),Fraction(0))
        # Every term has the same sign.
        lo,hi=(partial,partial+tail) if a>=0 else (partial-tail,partial)
        exact=None
    return {"version":"series-enclosure/v1","series":_series_record(kind,a,r),
            "terms":n,"partial":pack(partial),"tail":pack(tail),
            "interval":[pack(lo),pack(hi)],"exact":None if exact is None else pack(exact)}


def verify_enclosure(spec,terms,c):
    try:
        return c==enclose_series(spec,terms)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def uniform_geometric(amplitude_bound,ratio_bound,epsilon):
    """Uniform tail for any functions a(x),r(x) with |a|<=A, |r|<=rho<1.

    The caller must separately establish the envelope on the domain.
    """
    a,r=rational(amplitude_bound),rational(ratio_bound)
    if a<0 or not 0<=r<1:
        raise ValueError("invalid uniform geometric majorant")
    return series_modulus({"kind":"geometric","amplitude":a,"ratio":r},epsilon)


def verify_uniform_geometric(amplitude_bound,ratio_bound,epsilon,c):
    try:
        a,r=rational(amplitude_bound),rational(ratio_bound)
        return a>=0 and 0<=r<1 and verify_series_modulus(
            {"kind":"geometric","amplitude":a,"ratio":r},epsilon,c)
    except (ValueError,TypeError,ArithmeticError):
        return False
