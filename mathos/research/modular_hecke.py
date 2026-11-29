"""Independent eta-product q-expansion and finite Hecke identities.

The classical normalized weight-two newform of level 32 is
eta(4z)^2 eta(8z)^2. Its quadratic twists correspond to the odd
squarefree congruent curves by modularity and twisting.
The finite comparisons do not prove a new modularity theorem.
"""
from mathos.research import congruent_lfunction as lf
from mathos.research.bsd_engine import _prime
from mathos.research.polynomial_forms import _same


def _eta(terms):
    a=[0]*(terms+1)
    a[1]=1
    for step in (4,8):
        for j in range(step,terms,step):
            b=a[:]
            for n in range(1,terms+1):
                if n+j<=terms:
                    b[n+j]-=2*a[n]
                if n+2*j<=terms:
                    b[n+2*j]+=a[n]
            a=b
    return a


def _jacobi(a,n):
    if n<1 or n%2==0:
        raise ValueError("positive odd denominator required")
    a%=n
    out=1
    while a:
        while a%2==0:
            a//=2
            if n%8 in (3,5):
                out=-out
        a,n=n,a
        if a%4==n%4==3:
            out=-out
        a%=n
    return out if n==1 else 0


def expansion(d,terms):
    _,N,_=lf._data(d)
    if type(terms) is not int or not 1<=terms<=512:
        raise ValueError("terms 1..512 required")
    base=_eta(terms)
    a=[base[n]*_jacobi(d,n) if n%2 else 0 for n in range(1,terms+1)]
    actual=lf.coefficients(d,terms)
    return {"schema":"eta-quadratic-twist-expansion/v1","d":d,"level":N,
            "weight":2,"terms":terms,"eta_coefficients":base[1:],
            "twisted_coefficients":a,"elliptic_coefficients":actual,
            "prefix_matches":a==actual["coefficients"],
            "scope":"classical eta newform and twisting; finite comparison only"}


def verify_expansion(d,terms,c):
    try:
        return _same(c,expansion(d,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def hecke(d,prime,terms):
    if not _prime(prime) or type(terms) is not int or terms<1 or prime*terms>512:
        raise ValueError("prime and positive output length with p*length<=512 required")
    c=expansion(d,prime*terms)
    a=[0]+c["twisted_coefficients"]
    good=c["level"]%prime!=0
    v=[a[prime*n]+(prime*a[n//prime] if good and n%prime==0 else 0)
       for n in range(1,terms+1)]
    eigen=[a[prime]*a[n] for n in range(1,terms+1)]
    return {"schema":"weight-two-hecke-prefix/v1","expansion":c,"prime":prime,
            "operator":"T_p" if good else "U_p","length":terms,
            "eigenvalue":a[prime],"image":v,"eigen_multiple":eigen,
            "prefix_eigenidentity":v==eigen,"full_modularity_proved":False}


def verify_hecke(d,prime,terms,c):
    try:
        return _same(c,hecke(d,prime,terms))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
