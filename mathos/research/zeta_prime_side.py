"""Prime-side analytic certificates on the absolutely convergent half-plane.

Finite Euler products and their logarithmic derivatives include rational
tail estimates for all omitted primes. No prime-zero explicit formula
or critical-strip zero exclusion is inferred from these estimates.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import Grid,rational,pack,pack_box
from mathos.research.polynomial_forms import _same
from mathos.research import riemann_engine as re
from mathos.research import zeta_rectangles as zr


def euler(sigma,t,cutoff,bits=48):
    a,b=map(rational,(sigma,t))
    if a<=1 or type(cutoff) is not int or not 3<=cutoff<=4096:
        raise ValueError("Re(s)>1 and prime cutoff 3..4096 required")
    zr._params(1,bits)
    g=Grid(bits)
    zero=g.box(0)
    one=(g.box(1),zero)
    P=one
    D=(zero,zero)
    primes=re.prime_count(cutoff)["primes"]
    for p in primes:
        z=g.power_complex(p,a,b)
        den=(g.sub(g.box(1),z[0]),g.neg(z[1]))
        inv=g.complex_div(one,den)
        q=g.complex_div(z,den)
        if inv is None or q is None:
            raise ValueError("insufficient precision to resolve Euler factor")
        P=zr._mul(g,P,inv)
        L=g.log_int(p)
        D=zr._add(g,D,tuple(g.mul(x,L) for x in q))
    power=g.exp(g.scale_by(g.log_int(cutoff),1-a))[1]
    tail=power/(a-1)
    # log(x)*x^-a decreases for x>=3, since a>1 and log(3)>1.
    log_tail=power*(g.log_int(cutoff)[1]/(a-1)+1/(a-1)**2)
    return {"schema":"zeta-euler-prime-side/v1","sigma":pack(a),"t":pack(b),
            "cutoff":cutoff,"bits":bits,"primes":primes,
            "finite_euler_product":pack_box(P),"dirichlet_tail_upper":pack(tail),
            "zeta_box":pack_box(tuple(g.widen(x,tail) for x in P)),
            "finite_negative_log_derivative":pack_box(D),
            "log_derivative_tail_upper":pack(log_tail),
            "negative_log_derivative_box":pack_box(tuple(g.widen(x,log_tail) for x in D)),
            "scope":"absolute convergence and Euler product on Re(s)>1"}


def verify_euler(sigma,t,cutoff,bits,c):
    try:
        return _same(c,euler(sigma,t,cutoff,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def prime_powers(cutoff):
    """Exact Chebyshev prime-power multiplicities, before logarithms."""
    if type(cutoff) is not int or not 0<=cutoff<=100000:
        raise ValueError("cutoff 0..100000 required")
    primes=re.prime_count(cutoff)["primes"]
    rows=[]
    for p in primes:
        q=p
        while q<=cutoff:
            rows.append([q,p])
            q*=p
    return {"schema":"prime-power-support/v1","cutoff":cutoff,
            "powers":sorted(rows),"count":len(rows)}


def verify_prime_powers(cutoff,c):
    try:
        return _same(c,prime_powers(cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def chebyshev(cutoff,bits=48):
    w=prime_powers(cutoff)
    zr._params(1,bits)
    g=Grid(bits)
    logs={p:g.log_int(p) for p in {p for _,p in w["powers"]}}
    total=g.box(0)
    for _,p in w["powers"]:
        total=g.add(total,logs[p])
    return {"schema":"finite-chebyshev-psi/v1","prime_powers":w,
            "bits":bits,"psi_interval":list(map(pack,total))}


def verify_chebyshev(cutoff,bits,c):
    try:
        return _same(c,chebyshev(cutoff,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
