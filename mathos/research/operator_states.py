"""Finite matrix-algebra states and GNS Gram certificates.

Real rational matrices with transpose involution, complexifiable to
the usual matrix *-algebra. A positive trace-one density defines
a state; the GNS quotient is by zero-norm matrices. This does not
construct an infinite operator algebra or a quantum field theory.
"""
from fractions import Fraction
from mathos.research import rational_cohomology as rc
from mathos.research.finite_spectral_gap import _ldl,_symmetric
from mathos.research.hilbert_operators import _verify_psd
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _trace(a):
    return sum((a["entries"][i][i] for i in range(a["rows"])),Fraction(0))


def _psd(A):
    w=_ldl(A)
    if w is None or not _verify_psd(A,w):
        raise ValueError("positive semidefinite witness required")
    return w


def _mat(n,a):
    a=rc._read(a)
    if (a["rows"],a["cols"])!=(n,n):
        raise ValueError("matrix algebra dimension mismatch")
    return a


def _state(rho):
    D=_symmetric(rho)
    if _trace(D)!=1:
        raise ValueError("trace-one density required")
    return D,_psd(D)


def _inner(D,A,B):
    return _trace(rc._mul(D,rc._mul(rc._transpose(A),B)))


def _gram(D,As):
    n=len(As)
    return rc.matrix(n,n,[[_inner(D,A,B) for B in As] for A in As])


def gns(rho,observables):
    D,w=_state(rho)
    n=D["rows"]
    if type(observables) is not list:
        raise ValueError("observable list required")
    As=[_mat(n,A) for A in observables]
    G=_gram(D,As)
    if G!=rc._transpose(G):
        raise ArithmeticError("Gram symmetry failed")
    R,pivots,_=rc._reduce(G)
    _,density_pivots,_=rc._reduce(D)
    return {"schema":"finite-matrix-gns/v1","density":rc._packed(D),"density_psd":w,
            "observables":[rc._packed(A) for A in As],
            "expectations":[pack(_trace(rc._mul(D,A))) for A in As],
            "gram":rc._packed(G),"gram_psd":_psd(G),
            "span_dimension":len(pivots),"nullspace":rc._packed(rc._kernel(R,pivots)),
            "full_gns_dimension":n*len(density_pivots),
            "scope":"finite matrix algebra state and quotient inner product"}


def verify_gns(rho,observables,c):
    try:
        return _same(c,gns(rho,observables))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def left_action(rho,observables,operator,norm_bound):
    D,_=_state(rho)
    n=D["rows"]
    if type(observables) is not list:
        raise ValueError("observable list required")
    As=[_mat(n,A) for A in observables]
    L=_mat(n,operator)
    q=rational(norm_bound)
    if q<0:
        raise ValueError("nonnegative operator bound required")
    LL=rc._mul(rc._transpose(L),L)
    Q=rc.matrix(n,n,[[(q*q if i==j else 0)-LL["entries"][i][j]
                      for j in range(n)] for i in range(n)])
    proof=_psd(Q)
    G=_gram(D,As)
    B=_gram(D,[rc._mul(L,A) for A in As])
    m=len(As)
    diff=rc.matrix(m,m,[[q*q*G["entries"][i][j]-B["entries"][i][j]
                         for j in range(m)] for i in range(m)])
    return {"schema":"finite-gns-left-action/v1","state":gns(rho,observables),
            "operator":rc._packed(L),"norm_bound":pack(q),"operator_psd":proof,
            "image_gram":rc._packed(B),"gram_difference_psd":_psd(diff),
            "scope":"left action descends to the GNS quotient, finite algebra"}


def verify_left_action(rho,observables,operator,norm_bound,c):
    try:
        return _same(c,left_action(rho,observables,operator,norm_bound))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
