"""Infinite real l2 vectors and diagonal operators with exact tail bounds.

A vector has a finite prefix followed by a geometric tail a*r^j, j>=0.
A diagonal operator has finitely many exceptional entries followed by
a constant multiplier. No truncation is used in norm or fixed-point
identities for these represented infinite families.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack


def _vector(v):
    if type(v) is not dict or set(v)!={"prefix","amplitude","ratio"} or type(v["prefix"]) is not list:
        raise ValueError("invalid l2 vector")
    p=list(map(rational,v["prefix"]))
    a,r=rational(v["amplitude"]),rational(v["ratio"])
    if abs(r)>=1:
        raise ValueError("strictly contracting geometric tail required")
    return p,a,r


def _diagonal(d):
    if type(d) is not dict or set(d)!={"prefix","tail"} or type(d["prefix"]) is not list:
        raise ValueError("invalid diagonal operator")
    return list(map(rational,d["prefix"])),rational(d["tail"])


def _vrecord(p,a,r):
    return {"prefix":[pack(x) for x in p],"amplitude":pack(a),"ratio":pack(r)}


def _drecord(p,t):
    return {"prefix":[pack(x) for x in p],"tail":pack(t)}


def _entry(p,a,r,i):
    return p[i] if i<len(p) else a*r**(i-len(p))


def _norm(p,a,r):
    return sum((x*x for x in p),Fraction(0))+a*a/(1-r*r)


def norm_squared(v):
    return _norm(*_vector(v))


def inner_product(u,v):
    """Exact real inner product of two represented infinite sequences."""
    p,a,r=_vector(u)
    q,b,s=_vector(v)
    n=max(len(p),len(q))
    finite=sum((_entry(p,a,r,i)*_entry(q,b,s,i) for i in range(n)),Fraction(0))
    return finite+a*r**(n-len(p))*b*s**(n-len(q))/(1-r*s)


def projection(v,terms):
    """Orthogonal projection onto the first terms coordinates, exact tail energy."""
    p,a,r=_vector(v)
    if type(terms) is not int or terms<0:
        raise ValueError("nonnegative projection dimension required")
    projected=[_entry(p,a,r,i) for i in range(terms)]
    energy=sum((x*x for x in projected),Fraction(0))
    tail=_norm(p,a,r)-energy
    if tail<0:
        raise ArithmeticError("negative tail energy")
    return {"version":"l2-projection/v1","vector":_vrecord(p,a,r),"terms":terms,
            "projection":[pack(x) for x in projected],"energy":pack(energy),
            "tail_energy":pack(tail),"total_energy":pack(energy+tail)}


def verify_projection(v,terms,c):
    try:
        return c==projection(v,terms)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tail_modulus(v,epsilon):
    """First N whose l2 projection error is strictly smaller than epsilon.

    Tail energy is monotone. Evaluate the geometric tail directly, without
    materializing N coordinates; exponential integer growth still costs RAM.
    """
    p,a,r=_vector(v)
    eps=rational(epsilon)
    if eps<=0:
        raise ValueError("positive tolerance required")
    def energy(n):
        if n<len(p):
            return sum((x*x for x in p[n:]),Fraction(0))+a*a/(1-r*r)
        return a*a*r**(2*(n-len(p)))/(1-r*r)
    if energy(0)<eps*eps:
        n=0
    else:
        lo,hi=0,1
        while energy(hi)>=eps*eps:
            lo,hi=hi,2*hi
        while hi-lo>1:
            mid=(lo+hi)//2
            if energy(mid)<eps*eps:
                hi=mid
            else:
                lo=mid
        n=hi
    return {"version":"l2-tail-modulus/v1","vector":_vrecord(p,a,r),
            "epsilon":pack(eps),"terms":n,"tail_energy":pack(energy(n))}


def verify_tail_modulus(v,epsilon,c):
    try:
        return c==tail_modulus(v,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def diagonal_certificate(d):
    """Exact operator norm and spectral set of an eventually constant diagonal.

    All listed eigenvalues occur on coordinate vectors; the tail value has
    infinite multiplicity. The spectrum is exactly this finite set.
    """
    p,t=_diagonal(d)
    spectrum=sorted(set([*p,t]))
    nonzero=[abs(x) for x in spectrum if x]
    return {"version":"l2-diagonal/v1","operator":_drecord(p,t),
            "norm":pack(max(map(abs,spectrum))),"spectrum":[pack(x) for x in spectrum],
            "positive_semidefinite":all(x>=0 for x in spectrum),
            "absolute_gap":pack(min(nonzero)) if nonzero else None}


def verify_diagonal(d,c):
    try:
        return c==diagonal_certificate(d)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def diagonal_apply(d,v):
    """Apply the infinite operator exactly, keeping the tail symbolic."""
    p,t=_diagonal(d)
    q,a,r=_vector(v)
    n=max(len(p),len(q))
    return {"prefix":[(p[i] if i<len(p) else t)*_entry(q,a,r,i) for i in range(n)],
            "amplitude":t*a*r**(n-len(q)),"ratio":r}


def fixed_point(d,b):
    """Solve x=D*x+b on l2 when the diagonal norm is strictly below one."""
    p,t=_diagonal(d)
    q,a,r=_vector(b)
    norm=max(map(abs,[*p,t]))
    if norm>=1:
        raise ValueError("strict contraction required")
    n=max(len(p),len(q))
    x=[_entry(q,a,r,i)/(1-(p[i] if i<len(p) else t)) for i in range(n)]
    tail=a*r**(n-len(q))/(1-t)
    return {"version":"l2-fixed-point/v1","operator":diagonal_certificate(d),
            "offset":_vrecord(q,a,r),"solution":_vrecord(x,tail,r),
            "solution_norm_squared":pack(_norm(x,tail,r))}


def verify_fixed_point(d,b,c):
    try:
        return c==fixed_point(d,b)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def fourier_energy(v,order):
    """Weighted l2 energy sum (1+j)^order |v_j|^2, integer order>=0.

    Interpret v as coefficients in an orthonormal one-sided Fourier basis.
    The tail is evaluated by exact Eulerian moments of the geometric series.
    These are coefficient-space weights, not a general Sobolev norm on a PDE.
    """
    from math import comb
    p,a,r=_vector(v)
    if type(order) is not int or order<0:
        raise ValueError("nonnegative integer weight required")
    t=r*r
    # M_k=sum j^k t^j. Shift the summation index by one and expand.
    M=[1/(1-t)]
    for k in range(1,order+1):
        M.append(t*sum(comb(k,i)*M[i] for i in range(k))/(1-t))
    start=len(p)+1
    tail=a*a*sum(comb(order,i)*start**(order-i)*M[i] for i in range(order+1))
    finite=sum(((i+1)**order*x*x for i,x in enumerate(p)),Fraction(0))
    return {"version":"weighted-fourier-l2/v1","vector":_vrecord(p,a,r),"order":order,
            "moments":[pack(x) for x in M],"prefix_energy":pack(finite),
            "tail_energy":pack(tail),"energy":pack(finite+tail)}


def verify_fourier_energy(v,order,c):
    try:
        return c==fourier_energy(v,order)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
