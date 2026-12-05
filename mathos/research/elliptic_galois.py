"""Local Frobenius representations at good odd primes.

The characteristic polynomial comes from actual elliptic curve point
counts. For a separable reduction mod ell it determines the conjugacy
class; repeated eigenvalues may require additional geometric data.
The ell=2 action is determined exactly by the cubic root permutation.
No global ell-adic representation is constructed.
"""
from mathos.research import bsd_engine as ec, arithmetic_cohomology as ac
from mathos.research.polynomial_forms import _same


def frobenius(curve,prime,ell,degree=1):
    if not ec._prime(ell) or ell==prime or ell>257:
        raise ValueError("prime-to-characteristic coefficient prime <=257 required")
    if type(degree) is not int or not 1<=degree<=256:
        raise ValueError("extension degree 1..256 required")
    local=ec.local_factor(curve,prime)
    a=local["trace"]
    p=prime
    T=[[0,(-p)%ell],[1,a%ell]]
    disc=(a*a-4*p)%ell
    models=[("companion",T)]
    reason="separable characteristic polynomial"
    if ell==2:
        E=ec._curve(curve)
        # ec.curve stores integral a,b; count roots of the cubic by
        # recovering the rational 2-torsion count from the curve.
        roots=sum((x*x*x+E["a"]*x+E["b"])%p==0 for x in range(p))
        if roots==3:
            models=[("scalar",ac._id(2))]
        elif roots not in (0,1):
            raise ArithmeticError("impossible separable cubic root count")
        reason="permutation of the three nonzero geometric 2-torsion points"
    elif disc==0:
        lam=a*pow(2,-1,ell)%ell
        scalar=[[lam,0],[0,lam]]
        if lam==1 and (p+1-a)%(ell*ell):
            reason="scalar identity excluded by rational point-count divisibility"
        else:
            models.append(("scalar",scalar))
            reason="repeated root: both scalar and Jordan classes retained"
    records=[]
    for name,M in models:
        P,_=ac._power_norm(M,degree,ell)
        records.append({"type":name,"matrix":M,"extension_action":P,
                        "cohomology":ac.finite_field_galois(ell,p,degree,P)})
    return {"schema":"elliptic-local-frobenius/v1","local":local,"ell":ell,
            "extension_degree":degree,"characteristic_polynomial":[p%ell,(-a)%ell,1],
            "conjugacy_class_resolved":len(models)==1,"reason":reason,
            "possible_classes":records,"global_representation_verified":False}


def verify_frobenius(curve,prime,ell,degree,c):
    try:
        return _same(c,frobenius(curve,prime,ell,degree))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
