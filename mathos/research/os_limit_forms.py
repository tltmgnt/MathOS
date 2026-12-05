"""Reflection Gram quotient and conditional uniform-gap limit machinery.

Finite input matrices encode observable inner products and one-step
transfer forms, with the first observable the normalized vacuum.
A compressed transfer need not compose at multiple times. An explicit
infinite diagonal benchmark supplies genuine compatible time kernels.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc
from mathos.research.operator_states import _psd


def _difference(A,B,factor=1):
    return rc.matrix(A["rows"],A["cols"],[[x-factor*y for x,y in zip(a,b)]
                     for a,b in zip(A["entries"],B["entries"])])


def _scale(A,s):
    return rc.matrix(A["rows"],A["cols"],[[s*x for x in a] for a in A["entries"]])


def _data(gram,transfer,rate):
    G,H=map(rc._read,(gram,transfer))
    n=G["rows"]
    r=rational(rate)
    if n<1 or G["cols"]!=n or (H["rows"],H["cols"])!=(n,n) or not 0<=r<1:
        raise ValueError("nonempty square forms and rate in [0,1) required")
    if G!=rc._transpose(G) or H!=rc._transpose(H) or G["entries"][0][0]!=1:
        raise ValueError("symmetric forms and normalized vacuum required")
    if G["entries"][0]!=H["entries"][0]:
        raise ValueError("transfer must preserve the vacuum form")
    P=rc.matrix(n,n,[[G["entries"][i][0]*G["entries"][0][j]
                      for j in range(n)] for i in range(n)])
    Q=_difference(G,P)
    K=_difference(H,P)
    return G,H,P,Q,K,r,[_psd(A) for A in (G,Q,K,_difference(_scale(Q,r),K))]


def _sub(A,rows,cols):
    return rc.matrix(len(rows),len(cols),[[A["entries"][i][j] for j in cols] for i in rows])


def _solve(A,B):
    n=A["rows"]
    m=B["cols"]
    aug=rc.matrix(n,n+m,[x+y for x,y in zip(A["entries"],B["entries"])])
    R,p,_=rc._reduce(aug)
    if p!=list(range(n)):
        raise ArithmeticError("singular quotient metric")
    X=_sub(R,list(range(n)),list(range(n,n+m)))
    if rc._mul(A,X)!=B:
        raise ArithmeticError("quotient solve failed")
    return X


def reconstruct(gram,transfer,rate):
    """G>=0 and 0<=H-P<=r(G-P) give a positive bounded operator
    on the Gram quotient with a unique vacuum and excited rate <=r.
    Null vectors are removed; the operator on the supplied span is
    a compression unless invariant-span hypotheses are established.
    """
    G,H,P,Q,K,r,proof=_data(gram,transfer,rate)
    R,p,_=rc._reduce(G)
    n=G["rows"]
    B=_sub(G,p,p)
    C=_solve(B,_sub(G,p,list(range(n))))
    HB=_sub(H,p,p)
    T=_solve(B,HB)
    if rc._mul(rc._transpose(C),rc._mul(B,C))!=G:
        raise ArithmeticError("Gram quotient failed")
    if rc._mul(rc._transpose(C),rc._mul(HB,C))!=H:
        raise ArithmeticError("transfer fails to descend")
    return {"schema":"reflection-quotient-transfer/v1","gram":rc._packed(G),
            "transfer_form":rc._packed(H),"vacuum_form":rc._packed(P),
            "excited_rate_upper":pack(r),"psd_witnesses":proof,
            "basis_indices":p,"quotient_dimension":len(p),
            "nullspace":rc._packed(rc._kernel(R,p)),
            "quotient_metric":rc._packed(B),"coordinates":rc._packed(C),
            "compressed_operator":rc._packed(T),"vacuum_dimension":1,
            "scope":"one-step positive Gram quotient; not full continuum OS reconstruction"}


def verify_reconstruction(gram,transfer,rate,c):
    try:
        return _same(c,reconstruct(gram,transfer,rate))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def limit_error(coefficients,entry_error):
    """Entrywise convergence of any symmetric quadratic form yields
    |c^T (A_n-A)c| <= error * ||c||_1^2.
    For each finite test set this transfers PSD and a common
    excited-rate inequality when their constituent forms converge.
    No finite sample can establish the required all-index convergence.
    """
    if type(coefficients) is not list:
        raise ValueError("coefficient list required")
    xs=list(map(rational,coefficients))
    e=rational(entry_error)
    if e<0:
        raise ValueError("nonnegative entry error required")
    return {"schema":"conditional-reflection-limit-error/v1",
            "coefficients":list(map(pack,xs)),"entry_error":pack(e),
            "quadratic_error_upper":pack(e*sum(map(abs,xs))**2),
            "all_index_convergence_verified":False,
            "scope":"conditional form convergence; no OS axioms inferred from samples"}


def verify_limit_error(coefficients,entry_error,c):
    try:
        return _same(c,limit_error(coefficients,entry_error))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def diagonal_family(rate,times,retained,step):
    """On R vacuum direct sum l2(j>=1), T has excited eigenvalues r^j.
    Insertions are T^t f, f_j=2^(-j/2). Their exact limiting Gram
    entries are r^m/(2-r^m), m=t+s. The vacuum is included separately.
    Omitted Gram/transfer entries <=2^-N. The common gap is positive.
    """
    r,h=map(rational,(rate,step))
    if not 0<r<1 or h<=0 or type(retained) is not int or retained<0:
        raise ValueError("strict positive rate, step and natural retained count required")
    if type(times) is not list or any(type(t) is not int or t<0 for t in times):
        raise ValueError("nonnegative integer insertion times required")
    n=len(times)+1
    def make(shift,N=None):
        a=[[Fraction(int(i==j==0)) if i==0 or j==0 else
            (r**(times[i-1]+times[j-1]+shift)/(2-r**(times[i-1]+times[j-1]+shift))
             if N is None else
             sum((Fraction(1,2)**k*r**(k*(times[i-1]+times[j-1]+shift))
                  for k in range(1,N+1)),Fraction(0)))
            for j in range(n)] for i in range(n)]
        return rc.matrix(n,n,a)
    G,H=make(0),make(1)
    A,B=make(0,retained),make(1,retained)
    e=Fraction(1,2)**retained
    for L,S in ((G,A),(H,B)):
        if any(not 0<=x-y<=e for u,v in zip(L["entries"],S["entries"]) for x,y in zip(u,v)):
            raise ArithmeticError("diagonal tail bound failed")
    return {"schema":"diagonal-reflection-continuum-time-model/v1",
            "rate":pack(r),"step":pack(h),"times":times[:],"retained":retained,
            "truncated":reconstruct(A,B,r),"limit":reconstruct(G,H,r),
            "entry_tail_upper":pack(e),"physical_gap_lower":pack((1-r)/h),
            "continuum_generator":"H e_j = j*(-log(r))/step * e_j, vacuum energy zero",
            "scope":"explicit diagonal quantum mechanics, not relativistic QFT"}


def verify_diagonal(rate,times,retained,step,c):
    try:
        return _same(c,diagonal_family(rate,times,retained,step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
