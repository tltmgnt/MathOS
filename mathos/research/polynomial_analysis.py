"""Exact polynomial continuity, derivative and uniform series witnesses."""
from fractions import Fraction
from math import comb
from mathos.research.analytic_intervals import rational,pack
from mathos.research.certified_convergence import uniform_geometric


def _poly(coefficients):
    if type(coefficients) is not list:
        raise ValueError("expected coefficients in ascending degree")
    p=[rational(x) for x in coefficients]
    while p and not p[-1]:
        p.pop()
    return p


def _domain(interval):
    if type(interval) is not list or len(interval)!=2:
        raise ValueError("closed rational interval required")
    a,b=map(rational,interval)
    if a>b:
        raise ValueError("reversed interval")
    return a,b


def _evaluate(p,x):
    v=Fraction(0)
    for c in reversed(p):
        v=v*x+c
    return v


def evaluate(coefficients,x):
    return _evaluate(_poly(coefficients),rational(x))


def _sup(p,r):
    return sum((abs(c)*r**i for i,c in enumerate(p)),Fraction(0))


def _derivative(p):
    return [i*c for i,c in enumerate(p) if i]


def polynomial_bounds(coefficients,interval):
    """Bound |p| and its Lipschitz constant on the entire real interval."""
    p=_poly(coefficients)
    a,b=_domain(interval)
    r=max(abs(a),abs(b))
    d=_derivative(p)
    return {"version":"polynomial-analysis/v1","coefficients":[pack(c) for c in p],
            "interval":[pack(a),pack(b)],"absolute_bound":pack(_sup(p,r)),
            "lipschitz":pack(_sup(d,r)),"derivative":[pack(c) for c in d]}


def verify_bounds(coefficients,interval,c):
    try:
        return c==polynomial_bounds(coefficients,interval)
    except (ValueError,TypeError,ArithmeticError):
        return False


def continuity(coefficients,interval,epsilon):
    """Uniform epsilon-delta modulus for all points in the interval."""
    p=_poly(coefficients)
    a,b=_domain(interval)
    eps=rational(epsilon)
    if eps<=0:
        raise ValueError("positive epsilon required")
    L=_sup(_derivative(p),max(abs(a),abs(b)))
    delta=eps/L if L else Fraction(1)
    return {"version":"polynomial-continuity/v1","bounds":polynomial_bounds(coefficients,interval),
            "epsilon":pack(eps),"delta":pack(delta)}


def verify_continuity(coefficients,interval,epsilon,c):
    try:
        return c==continuity(coefficients,interval,epsilon)
    except (ValueError,TypeError,ArithmeticError):
        return False


def differentiation(coefficients,point,epsilon):
    """For 0<|h|<delta, certify |(p(x+h)-p(x))/h-p'(x)|<epsilon.

    Expand each monomial with the binomial theorem. For |h|<=1
    the absolute remainder of the difference quotient is bounded by
    |h| times sum of absolute coefficients of all higher-order terms.
    """
    p=_poly(coefficients)
    x,eps=rational(point),rational(epsilon)
    if eps<=0:
        raise ValueError("positive epsilon required")
    B=sum((abs(c)*comb(i,j)*abs(x)**(i-j)
           for i,c in enumerate(p) for j in range(2,i+1)),Fraction(0))
    delta=min(Fraction(1),eps/B) if B else Fraction(1)
    return {"version":"polynomial-derivative/v1","coefficients":[pack(c) for c in p],
            "point":pack(x),"epsilon":pack(eps),"derivative":pack(_evaluate(_derivative(p),x)),
            "remainder_factor":pack(B),"delta":pack(delta)}


def verify_differentiation(coefficients,point,epsilon,c):
    try:
        return c==differentiation(coefficients,point,epsilon)
    except (ValueError,TypeError,ArithmeticError):
        return False


def polynomial_geometric(amplitude,ratio,interval,epsilon):
    """Prove uniform convergence of sum a(x)*r(x)^n on a real interval.

    The polynomial envelope is established by exact coefficient bounds.
    Failure of this sufficient contraction test proves no divergence.
    """
    from mathos.research.analytic_intervals import unpack
    a=polynomial_bounds(amplitude,interval)
    r=polynomial_bounds(ratio,interval)
    eps=rational(epsilon)
    if eps<=0:
        raise ValueError("positive epsilon required")
    A,R=unpack(a["absolute_bound"]),unpack(r["absolute_bound"])
    return {"version":"polynomial-geometric/v1","amplitude":a,"ratio":r,"epsilon":pack(eps),
            "status":"uniform_tail" if R<1 else "inconclusive",
            "modulus":uniform_geometric(A,R,eps) if R<1 else None}


def verify_polynomial_geometric(amplitude,ratio,interval,epsilon,c):
    try:
        return c==polynomial_geometric(amplitude,ratio,interval,epsilon)
    except (ValueError,TypeError,ArithmeticError):
        return False
