"""Bounded regularized Bernoulli p-adic measure and Iwasawa benchmarks.

For c prime to p, regularize the first Bernoulli distribution:
mu_c(a+p^n Z_p)=B1(a/p^n)-c B1(b/p^n), b=c^-1 a mod p^n.
This is integral in Z_p and satisfies the refinement identity.
The resulting measure is not an elliptic-curve p-adic L-function.
"""
from math import comb
from mathos.research.bsd_engine import _prime
from mathos.research.polynomial_forms import _same


def _params(p,c,level):
    if not _prime(p) or p>31 or type(c) is not int or not 1<c<=10000 or c%p==0:
        raise ValueError("prime <=31 and integer regularizer prime to p required")
    if type(level) is not int or not 0<=level<=16 or p**level>100000:
        raise ValueError("level 0..16 with at most 100000 residues required")
    return p**level


def _mass2(a,m,c,inv):
    b=(inv*a)%m
    return 2*((a-c*b)//m)+c-1


def distribution(p,c,level):
    m=_params(p,c,level)
    inv=pow(c,-1,m) if m>1 else 0
    rows=[_mass2(a,m,c,inv) for a in range(m)]
    if p==2 and any(x%2 for x in rows):
        raise ArithmeticError("2-adic integrality failed")
    if sum(rows)!=c-1:
        raise ArithmeticError("mass normalization failed")
    # Store twice the mass, an exact integer even for p=2.
    return {"schema":"regularized-bernoulli-distribution/v1","prime":p,
            "regularizer":c,"level":level,"modulus":m,"twice_masses":rows,
            "twice_total_mass":c-1,"p_integral":True}


def verify_distribution(p,c,level,w):
    try:
        return _same(w,distribution(p,c,level))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def refinement(p,c,level):
    a=distribution(p,c,level)
    b=distribution(p,c,level+1)
    m=a["modulus"]
    sums=[sum(b["twice_masses"][i+j*m] for j in range(p)) for i in range(m)]
    if sums!=a["twice_masses"]:
        raise ArithmeticError("Bernoulli refinement failed")
    return {"schema":"regularized-measure-refinement/v1","coarse":a,"fine":b,
            "marginal_matches":True,"scope":"explicit distribution identity at every level by Bernoulli summation"}


def verify_refinement(p,c,level,w):
    try:
        return _same(w,refinement(p,c,level))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _factorial_valuation(p,j):
    v=0
    while j:
        j//=p
        v+=j
    return v


def amice(p,c,level,degree,precision,units_only=False):
    """Enclose integral binom(x,j) dmu modulo p^precision.

    For x=y mod p^n the numerator polynomial difference is
    divisible by p^n. Division by j! loses at most v_p(j!).
    The measure is p-integral, so finite sums stabilize at
    precision <= n-v_p(j!). On units require level >=1.
    """
    if type(degree) is not int or not 0<=degree<=32 or type(precision) is not int or not 1<=precision<=16 or type(units_only) is not bool:
        raise ValueError("degree 0..32, precision 1..16 and boolean units flag required")
    w=distribution(p,c,level)
    if level<precision+_factorial_valuation(p,degree):
        raise ValueError("level insufficient for certified moment precision")
    m=p**precision
    coeff=[0]*(degree+1)
    inv2=pow(2,-1,m) if p!=2 else None
    for a,t in enumerate(w["twice_masses"]):
        if units_only and a%p==0:
            continue
        mass=t//2 if p==2 else t*inv2%m
        for j in range(min(a,degree)+1):
            coeff[j]=(coeff[j]+mass*comb(a,j))%m
    return {"schema":"bernoulli-amice-prefix/v1","prime":p,"regularizer":c,
            "level":level,"degree":degree,"precision":precision,"modulus":m,
            "units_only":units_only,"coefficients_mod":coeff,
            "minimum_level":precision+_factorial_valuation(p,degree),
            "elliptic_padic_lfunction_verified":False}


def verify_amice(p,c,level,degree,precision,units_only,w):
    try:
        return _same(w,amice(p,c,level,degree,precision,units_only))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def polynomial_invariants(p,precision,coefficients):
    """Iwasawa mu and lambda for a polynomial with all coefficients
    known modulo p^precision and no terms beyond the supplied degree.
    If all vanish modulo the modulus, neither invariant is resolved.
    Not valid for an arbitrary power-series prefix.
    """
    if not _prime(p) or p>31 or type(precision) is not int or not 1<=precision<=32:
        raise ValueError("prime <=31 and precision 1..32 required")
    m=p**precision
    if type(coefficients) is not list or not 1<=len(coefficients)<=4096 or any(type(a) is not int or not 0<=a<m for a in coefficients):
        raise ValueError("canonical coefficient residues required")
    def val(a):
        if a==0:
            return precision
        n=0
        while a%p==0:
            n+=1
            a//=p
        return n
    vs=list(map(val,coefficients))
    mu=min(vs)
    return {"schema":"iwasawa-polynomial-invariants/v1","prime":p,
            "precision":precision,"coefficients_mod":coefficients[:],
            "mu":mu if mu<precision else None,
            "mu_lower":mu,"lambda":vs.index(mu) if mu<precision else None,
            "scope":"polynomial lifts only, no assertion for an infinite unknown tail"}


def verify_invariants(p,precision,coefficients,w):
    try:
        return _same(w,polynomial_invariants(p,precision,coefficients))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
