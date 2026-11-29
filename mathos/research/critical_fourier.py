"""Exact sharp dyadic Fourier blocks on the normalized periodic 3-torus.

These are disjoint lattice shells, not smooth Littlewood-Paley
multipliers. All half-order squared Sobolev bounds are rational
enclosures, not numerical square-root evaluations.
"""
from fractions import Fraction
from math import isqrt
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _shell(k):
    return max(map(abs,k)).bit_length()-1


def _l1(v):
    return sum(abs(a)+abs(b) for a,b in v)


def _sqrt_bounds(n,bits):
    # floor(2^bits sqrt(n)), with an exact-square special case.
    q=1<<bits
    t=isqrt(n*q*q)
    return Fraction(t,q),Fraction(t if t*t==n*q*q else t+1,q)


def spectrum(rows,bits=16):
    if type(bits) is not int or not 0<=bits<=256:
        raise ValueError("square root precision must be 0..256 bits")
    f=local._initial(rows)
    blocks={}
    lower=upper=dyadic=Fraction(0)
    for (k,j),v in f.items():
        s=_shell(k)
        E=ns._norm2(v)
        blocks[s]=blocks.get(s,Fraction(0))+E
        if s>=0:
            a,b=_sqrt_bounds(ns._norm(k),bits)
            lower+=a*E
            upper+=b*E
            dyadic+=(1<<s)*E
    if not dyadic<=lower<=upper<=4*dyadic:
        raise ArithmeticError("dyadic H1/2 equivalence failed")
    return {"schema":"periodic-sharp-dyadic/v1","field":local._pack(f),
            "bits":bits,"blocks":[{"shell":s,"energy":pack(E)} for s,E in sorted(blocks.items())],
            "mean_energy":pack(blocks.get(-1,0)),"homogeneous_h_half_squared":[pack(lower),pack(upper)],
            "dyadic_h_half_squared":pack(dyadic),
            "besov_b_half_2_infinity_squared":pack(max(((1<<s)*E for s,E in blocks.items() if s>=0),default=0)),
            "scope":"sharp Fourier shells, homogeneous seminorms"}


def verify_spectrum(rows,bits,c):
    try:
        return _same(c,spectrum(rows,bits))
    except (TypeError,ValueError,KeyError,ArithmeticError):
        return False


def tail(rows,cutoff):
    if type(cutoff) is not int or cutoff<0:
        raise ValueError("nonnegative cubic cutoff required")
    f=local._initial(rows)
    total=sum((ns._norm2(v) for v in f.values()),Fraction(0))
    out={key:v for key,v in f.items() if max(map(abs,key[0]))>cutoff}
    E=sum((ns._norm2(v) for v in out.values()),Fraction(0))
    gradient=sum((ns._norm(k)*ns._norm2(v) for (k,j),v in out.items()),Fraction(0))
    if E*(cutoff+1)**2>gradient:
        raise ArithmeticError("tail Poincare inequality failed")
    return {"schema":"periodic-frequency-tail/v1","field":local._pack(f),"cutoff":cutoff,
            "tail":local._pack(out),"total_energy":pack(total),"tail_energy":pack(E),
            "tail_gradient_energy":pack(gradient),"fraction":pack(E/total if total else 0)}


def verify_tail(rows,cutoff,c):
    try:
        return _same(c,tail(rows,cutoff))
    except (TypeError,ValueError,KeyError,ArithmeticError):
        return False


def _block(f,s):
    return {key:v for key,v in f.items() if _shell(key[0])==s}


def interactions(first,second):
    """Exact shell-pair decomposition of P div(u tensor v).

    Every generated frequency is retained. The three categories are
    low-high, high-low and comparable (shell gap <=1); the zero mode
    is labeled -1. This is a finite sharp-shell analogue of Bony's
    decomposition, not a smooth multiplier boundedness theorem.
    """
    a,b=local._initial(first),local._initial(second)
    A=sorted({_shell(k) for k,j in a})
    B=sorted({_shell(k) for k,j in b})
    parts={name:{} for name in ("low_high","high_low","comparable")}
    for s in A:
        for t in B:
            name="low_high" if s<t-1 else "high_low" if t<s-1 else "comparable"
            for key,v in local._bilinear(_block(a,s),_block(b,t)).items():
                local._accumulate(parts[name],key,v)
    total={}
    for part in parts.values():
        for key,v in part.items():
            local._accumulate(total,key,v)
    if total!=local._bilinear(a,b):
        raise ArithmeticError("shell decomposition failed")
    return {"schema":"periodic-sharp-paraproduct/v1","first":local._pack(a),
            "second":local._pack(b),"parts":{k:local._pack(v) for k,v in parts.items()},
            "full":local._pack(total)}


def verify_interactions(first,second,c):
    try:
        return _same(c,interactions(first,second))
    except (TypeError,ValueError,KeyError,ArithmeticError):
        return False


def commutator(first,second,shell):
    """[P_shell,B(u,.)]v, where B is projected advection.

    Sharp shell symbol difference is evaluated per convolution pair.
    The returned l1 bound is the sum of absolute pair contributions,
    not a uniform smooth Coifman-Meyer commutator estimate.
    """
    if type(shell) is not int or shell< -1:
        raise ValueError("shell >= -1 required")
    a,b=local._initial(first),local._initial(second)
    direct=_block(local._bilinear(a,b),shell)
    for key,v in local._bilinear(a,_block(b,shell)).items():
        local._accumulate(direct,key,ns._vscale(v,-1))
    replay={}
    bound=Fraction(0)
    for (p,j),v in a.items():
        for (q,i),w in b.items():
            k=tuple(x+y for x,y in zip(p,q))
            diff=int(_shell(k)==shell)-int(_shell(q)==shell)
            if diff:
                z=ns._project(k,tuple(ns._mul(ns._i(ns._dot(k,v)),x) for x in w))
                local._accumulate(replay,(k,0),ns._vscale(z,diff))
                bound+=_l1(z)
    actual=sum((_l1(v) for v in direct.values()),Fraction(0))
    if direct!=replay or actual>bound:
        raise ArithmeticError("commutator replay failed")
    return {"schema":"periodic-sharp-commutator/v1","first":local._pack(a),"second":local._pack(b),
            "shell":shell,"commutator":local._pack(direct),"l1":pack(actual),"pair_bound":pack(bound)}


def verify_commutator(first,second,shell,c):
    try:
        return _same(c,commutator(first,second,shell))
    except (TypeError,ValueError,KeyError,ArithmeticError):
        return False
