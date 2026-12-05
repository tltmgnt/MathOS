"""Exact compact SU(2)/SU(3) character arithmetic.

Haar integrals of characters use the classical irreducible-character
orthogonality and tensor rules. SU(3) supports products of fundamental
and antifundamental characters via the Pieri rule. No finite sampling
of the continuous group is used.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _group(n):
    if type(n) is not int or n not in (2,3):
        raise ValueError("SU(2) or SU(3) required")


def _nat(x):
    if type(x) is not int or x<0:
        raise ValueError("nonnegative integer required")
    return x


def _su2(a,b):
    return range(abs(a-b),a+b+1,2)


def _su3(p,q,dual):
    if dual:
        return [(b,a) for a,b in _su3(q,p,False)]
    return [(p+1,q)]+([(p-1,q+1)] if p else [])+([(p,q-1)] if q else [])


def _dim(n,k):
    if n==2:
        return k+1
    p,q=k
    return (p+1)*(q+1)*(p+q+2)//2


def _record(n,terms):
    return [[k if n==2 else list(k),v] for k,v in sorted(terms.items())]


def tensor(n,factors):
    """SU2 labels are twice-spin integers; SU3 factors are +1/-1
    for fundamental/antifundamental. Multiplicities are exact integers.
    """
    _group(n)
    if type(factors) is not list or len(factors)>100:
        raise ValueError("factor list of length <=100 required")
    trivial=0 if n==2 else (0,0)
    terms={trivial:1}
    dim=1
    for f in factors:
        if n==2:
            _nat(f)
            if f>1000:
                raise ValueError("SU2 factor label <=1000 required")
            dim*=f+1
        else:
            if type(f) is not int or f not in (-1,1):
                raise ValueError("SU3 fundamental sign required")
            dim*=3
        nxt={}
        for k,m in terms.items():
            labels=_su2(k,f) if n==2 else _su3(*k,f==-1)
            for l in labels:
                nxt[l]=nxt.get(l,0)+m
        terms=nxt
    if sum(_dim(n,k)*m for k,m in terms.items())!=dim:
        raise ArithmeticError("tensor dimension mismatch")
    return {"schema":"compact-character-tensor/v1","group":n,"factors":factors[:],
            "multiplicities":_record(n,terms),"dimension":dim,
            "haar_integral":terms.get(trivial,0)}


def verify_tensor(n,factors,c):
    try:
        return _same(c,tensor(n,factors))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _label(n,k):
    if n==2:
        return _nat(k)
    if type(k) is not list or len(k)!=2:
        raise ValueError("SU3 highest weight [p,q] required")
    return tuple(map(_nat,k))


def _dual(n,k):
    return k if n==2 else k[::-1]


def _density(n,rows):
    _group(n)
    if type(rows) is not list:
        raise ValueError("character coefficient rows required")
    trivial=0 if n==2 else (0,0)
    a={}
    for row in rows:
        if type(row) is not list or len(row)!=2:
            raise ValueError("expected [label, coefficient]")
        k=_label(n,row[0])
        v=rational(row[1])
        if k==trivial or k in a or v<=0:
            raise ValueError("distinct nontrivial labels and positive coefficients required")
        a[k]=v
    if any(a.get(_dual(n,k))!=v for k,v in a.items()):
        raise ValueError("conjugation-symmetric character coefficients required")
    B=sum((_dim(n,k)*v for k,v in a.items()),Fraction(0))
    if B>=1:
        raise ValueError("strict positivity envelope requires sum dimension*coefficient < 1")
    return a,B


def density(n,rows):
    """Central real Haar density w=1+sum a_pi chi_pi.
    Nonnegative coefficients and B=sum a_pi dim(pi)<1 ensure
    1-B<=w<=1+B; Haar integral is one. Fourier convolution
    eigenvalues are a_pi/dim(pi) on matrix-coefficient sectors.
    """
    a,B=_density(n,rows)
    return {"schema":"compact-positive-character-density/v1","group":n,
            "coefficients":[[k if n==2 else list(k),pack(v)] for k,v in sorted(a.items())],
            "envelope":pack(B),"lower":pack(1-B),"upper":pack(1+B),
            "haar_integral":pack(1),"fourier_sectors":[
                {"label":k if n==2 else list(k),"dimension":_dim(n,k),
                 "multiplicity":_dim(n,k)**2,"eigenvalue":pack(v/_dim(n,k))}
                for k,v in sorted(a.items())]}


def verify_density(n,rows,c):
    try:
        return _same(c,density(n,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def convolution(n,rows,copies):
    """Convolve identical independent central laws. Schur's lemma
    gives coefficient d_pi*(a_pi/d_pi)^copies; zeros outside support.
    """
    a,B=_density(n,rows)
    if type(copies) is not int or copies<1:
        raise ValueError("positive convolution count required")
    coarse=[[k if n==2 else list(k),_dim(n,k)*(v/_dim(n,k))**copies] for k,v in sorted(a.items())]
    return {"schema":"compact-character-convolution/v1","input":density(n,rows),
            "copies":copies,"output":density(n,coarse)}


def verify_convolution(n,rows,copies,c):
    try:
        return _same(c,convolution(n,rows,copies))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
