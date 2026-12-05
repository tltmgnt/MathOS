"""Finite cyclic group cohomology over F_l and finite-field Galois H^1.

For a finite cyclic action T of order dividing m, the periodic resolution
alternates T-I and N=I+...+T^(m-1). Continuous absolute Galois H^1 of a
finite field is instead coker(T-I) on a finite discrete F_l module.
No identification of a supplied representation with geometric etale
cohomology is asserted.
"""
import json
from mathos.research.bsd_engine import _prime


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def _matrix(l,rows):
    if not _prime(l) or type(rows) is not list:
        raise ValueError("prime coefficient field and square matrix required")
    n=len(rows)
    if any(type(r) is not list or len(r)!=n or
           any(type(x) is not int or not 0<=x<l for x in r) for r in rows):
        raise ValueError("invalid canonical matrix")
    return [r[:] for r in rows]


def _id(n):
    return [[int(i==j) for j in range(n)] for i in range(n)]


def _zero(n):
    return [[0]*n for _ in range(n)]


def _add(a,b,l,sign=1):
    return [[(x+sign*y)%l for x,y in zip(r,s)] for r,s in zip(a,b)]


def _mul(a,b,l):
    n=len(a)
    return [[sum(a[i][k]*b[k][j] for k in range(n))%l
             for j in range(n)] for i in range(n)]


def _rank(a,l):
    a=[r[:] for r in a]
    n=len(a)
    i=0
    for j in range(n):
        k=next((k for k in range(i,n) if a[k][j]),None)
        if k is None:
            continue
        a[i],a[k]=a[k],a[i]
        t=pow(a[i][j],-1,l)
        a[i]=[t*x%l for x in a[i]]
        for k in range(n):
            if k!=i:
                t=a[k][j]
                a[k]=[(x-t*y)%l for x,y in zip(a[k],a[i])]
        i+=1
    return i


def _power_norm(T,m,l):
    """Binary concatenation of blocks (T^k, sum_{i<k} T^i)."""
    n=len(T)
    P,S=_id(n),_zero(n)
    Q,R=T,_id(n)
    while m:
        if m&1:
            S=_add(S,_mul(P,R,l),l)
            P=_mul(P,Q,l)
        R=_add(R,_mul(Q,R,l),l)
        Q=_mul(Q,Q,l)
        m>>=1
    return P,S


def cyclic_cohomology(l,m,action):
    T=_matrix(l,action)
    if type(m) is not int or m<1:
        raise ValueError("positive finite cyclic group order required")
    n=len(T)
    P,N=_power_norm(T,m,l)
    if P!=_id(n):
        raise ValueError("action does not satisfy T^m=I")
    D=_add(T,_id(n),l,-1)
    if _mul(D,N,l)!=_zero(n) or _mul(N,D,l)!=_zero(n):
        raise ArithmeticError("periodic differentials do not compose to zero")
    r,s=_rank(D,l),_rank(N,l)
    return {"schema":"finite-cyclic-cohomology/v1","prime":l,"order":m,
            "action":T,"difference":D,"norm":N,"ranks":[r,s],
            "H0_dimension":n-r,"H1_dimension":n-s-r,"H2_dimension":n-r-s}


def verify_cyclic(l,m,action,c):
    try:
        return _same(c,cyclic_cohomology(l,m,action))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def finite_field_galois(l,base_prime,degree,action):
    """Continuous H^0,H^1 for a supplied finite F_l Frobenius module.

    Gal(F_qbar/F_q) is procyclic. An invertible T on a finite module
    defines a continuous action by sending arithmetic Frobenius to T.
    H^0=ker(T-I); H^1=M/(T-I)M. This is not finite cyclic H^1 unless
    an appropriate finite quotient is chosen.
    """
    if not _prime(base_prime) or type(degree) is not int or degree<1:
        raise ValueError("finite field requires prime characteristic and positive degree")
    T=_matrix(l,action)
    n=len(T)
    if _rank(T,l)!=n:
        raise ValueError("Frobenius must be invertible")
    D=_add(T,_id(n),l,-1)
    r=_rank(D,l)
    return {"schema":"finite-field-galois-h01/v1","coefficient_prime":l,
            "field_characteristic":base_prime,"field_degree":degree,
            "frobenius":T,"difference":D,"rank":r,
            "H0_dimension":n-r,"H1_dimension":n-r}


def verify_galois(l,base_prime,degree,action,c):
    try:
        return _same(c,finite_field_galois(l,base_prime,degree,action))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def kummer(base_prime,degree,l):
    """Prime-to-characteristic roots of unity module mu_l over F_q.

    Arithmetic Frobenius acts as multiplication by q modulo l.
    Kummer theory identifies H^1(F_q,mu_l) with F_q^*/(F_q^*)^l.
    The certificate uses that established comparison, not its proof.
    """
    if not _prime(l) or not _prime(base_prime) or l==base_prime or type(degree) is not int or degree<1:
        raise ValueError("prime-to-characteristic Kummer coefficients required")
    q_mod=pow(base_prime,degree,l)
    c=finite_field_galois(l,base_prime,degree,[[q_mod]])
    return {"schema":"finite-field-kummer/v1","galois":c,
            "frobenius_multiplier":q_mod,"square_or_power_class_count":l**c["H1_dimension"]}


def verify_kummer(base_prime,degree,l,c):
    try:
        return _same(c,kummer(base_prime,degree,l))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
