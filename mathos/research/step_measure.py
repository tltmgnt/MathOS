"""Exact rational step-function integration on the unit interval.

Endpoints are measure-zero exceptions; values describe half-open cells.
Certificates are arithmetic evidence, not general Lean measure proofs.
"""
from fractions import Fraction
from bisect import bisect_right
from mathos.research.analytic_intervals import rational,pack


def _partition(points):
    if type(points) is not list:
        raise ValueError("partition list required")
    p=list(map(rational,points))
    if len(p)<2 or p[0]!=0 or p[-1]!=1 or any(a>=b for a,b in zip(p,p[1:])):
        raise ValueError("strict partition of [0,1] required")
    return p


def _read(f):
    if type(f) is not dict or set(f)!={"partition","values"} or type(f["values"]) is not list:
        raise ValueError("invalid step function")
    p=_partition(f["partition"])
    v=list(map(rational,f["values"]))
    if len(v)!=len(p)-1:
        raise ValueError("one value per cell required")
    return p,v


def _record(p,v):
    return {"partition":[pack(x) for x in p],"values":[pack(x) for x in v]}


def _cells(p,v,q,w):
    cuts=sorted(set(p+q))
    for a,b in zip(cuts,cuts[1:]):
        yield b-a,v[bisect_right(p,a)-1],w[bisect_right(q,a)-1]


def integral(f):
    p,v=_read(f)
    return sum(((b-a)*x for a,b,x in zip(p,p[1:],v)),Fraction(0))


def lp_power(f,power):
    p,v=_read(f)
    if type(power) is not int or power<1:
        raise ValueError("positive integer exponent required")
    return sum(((b-a)*abs(x)**power for a,b,x in zip(p,p[1:],v)),Fraction(0))


def inner_product(f,g):
    p,v=_read(f)
    q,w=_read(g)
    return sum((length*x*y for length,x,y in _cells(p,v,q,w)),Fraction(0))


def distance_power(f,g,power):
    if type(power) is not int or power<1:
        raise ValueError("positive integer exponent required")
    p,v=_read(f)
    q,w=_read(g)
    return sum((length*abs(x-y)**power for length,x,y in _cells(p,v,q,w)),Fraction(0))


def conditional_expectation(f,partition):
    """Orthogonal L2 projection onto the given partition's step space."""
    p,v=_read(f)
    q=_partition(partition)
    averages=[]
    for a,b in zip(q,q[1:]):
        mass=sum((max(Fraction(0),min(b,d)-max(a,c))*x
                  for c,d,x in zip(p,p[1:],v)),Fraction(0))
        averages.append(mass/(b-a))
    g={"partition":q,"values":averages}
    original=lp_power(f,2)
    projected=lp_power(g,2)
    error=distance_power(f,g,2)
    if original!=projected+error or inner_product(f,g)!=projected:
        raise ArithmeticError("orthogonal decomposition failed")
    return {"version":"step-conditional-expectation/v1","input":_record(p,v),
            "projection":_record(q,averages),"integral":pack(integral(f)),
            "l2_squared":pack(original),"projected_l2_squared":pack(projected),
            "error_squared":pack(error)}


def verify_projection(f,partition,c):
    try:
        return c==conditional_expectation(f,partition)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def dyadic_modulus(f,epsilon):
    """Uniform L2 approximation of a fixed step function by dyadic projections.

    Only cells containing a jump can contribute error. Their total length
    is at most jump_count*2^-level and the oscillation is at most max-min.
    No dyadic grid is materialized when computing this all-level modulus.
    """
    p,v=_read(f)
    eps=rational(epsilon)
    if eps<=0:
        raise ValueError("positive tolerance required")
    jumps=sum(x!=y for x,y in zip(v,v[1:]))
    B=jumps*(max(v)-min(v))**2
    level=0
    while B>=eps*eps*(1<<level):
        level+=1
    return {"version":"dyadic-l2-modulus/v1","input":_record(p,v),
            "epsilon":pack(eps),"jump_count":jumps,"factor":pack(B),
            "level":level,"error_squared_bound":pack(B/(1<<level))}


def verify_dyadic_modulus(f,epsilon,c):
    try:
        return c==dyadic_modulus(f,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def distributional_derivative(f,test):
    """Interior jumps and exact integration by parts against a PL test.

    The continuous piecewise-linear test has zero endpoint values.
    Its derivative exists a.e.; the signed jump measure is the
    distributional derivative on (0,1).
    """
    p,v=_read(f)
    if type(test) is not dict or set(test)!={"partition","values"} or type(test["values"]) is not list:
        raise ValueError("invalid continuous piecewise-linear test")
    q=_partition(test["partition"])
    w=list(map(rational,test["values"]))
    if len(w)!=len(q) or w[0]!=0 or w[-1]!=0:
        raise ValueError("test needs one value per knot and zero endpoints")
    slopes=[(b-a)/(y-x) for x,y,a,b in zip(q,q[1:],w,w[1:])]
    def at(x):
        i=bisect_right(q,x)-1
        return w[i]+slopes[i]*(x-q[i])
    jumps=[(x,b-a) for x,a,b in zip(p[1:-1],v,v[1:]) if a!=b]
    pairing=sum((a*at(x) for x,a in jumps),Fraction(0))
    integrated=-inner_product(f,{"partition":q,"values":slopes})
    if pairing!=integrated:
        raise ArithmeticError("integration by parts failed")
    return {"version":"step-distributional-derivative/v1","input":_record(p,v),
            "test":_record(q,w),"jumps":[[pack(x),pack(a)] for x,a in jumps],
            "pairing":pack(pairing),"negative_integral":pack(integrated),
            "total_variation":pack(sum((abs(a) for x,a in jumps),Fraction(0)))}


def verify_derivative(f,test,c):
    try:
        return c==distributional_derivative(f,test)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
