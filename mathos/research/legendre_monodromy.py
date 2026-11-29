"""Classical Legendre monodromy on a marked two-dimensional lattice.

Use the period row (A,B), with A real positive and B positive imaginary
at the real basepoint, and standard positively oriented generators
whose continuation acts on the right. Loop at infinity is the inverse
of the ordered product of the two finite generators.
"""
from mathos.research import rational_cohomology as rc
from mathos.research.polynomial_forms import _same


def _mul(A,B):
    return [[sum(A[i][k]*B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]


def _det(A):
    return A[0][0]*A[1][1]-A[0][1]*A[1][0]


def _inv(A):
    if _det(A)!=1:
        raise ValueError("unimodular matrix required")
    return [[A[1][1],-A[0][1]],[-A[1][0],A[0][0]]]


def _generators():
    a=[[1,2],[0,1]]
    b=[[1,0],[-2,1]]
    return {"0":a,"1":b,"infinity":_inv(_mul(a,b))}


def monodromy(word):
    if type(word) is not list or len(word)>128:
        raise ValueError("loop word of length <=128 required")
    generators=_generators()
    P=[[1,0],[0,1]]
    for row in word:
        if type(row) is not list or len(row)!=2 or type(row[0]) is not str or row[0] not in generators or type(row[1]) is not int or row[1] not in (-1,1):
            raise ValueError("expected [0|1|infinity, +1|-1] loop")
        T=generators[row[0]]
        P=_mul(P,T if row[1]==1 else _inv(T))
    if _det(P)!=1:
        raise ArithmeticError("symplectic determinant failed")
    return {"schema":"legendre-monodromy-word/v1","generators":generators,
            "word":word,"action":P,"determinant":1,
            "scope":"classical marked Legendre local system; loop composition by right multiplication"}


def verify_monodromy(word,c):
    try:
        return _same(c,monodromy(word))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def degeneration(cusp):
    if type(cusp) is not str or cusp not in _generators():
        raise ValueError("cusp must be 0, 1 or infinity")
    T=_generators()[cusp]
    cover=2 if cusp=="infinity" else 1
    U=_mul(T,T) if cover==2 else T
    N=[[U[i][j]-int(i==j) for j in range(2)] for i in range(2)]
    if _mul(N,N)!=[[0,0],[0,0]]:
        raise ArithmeticError("not square-zero monodromy logarithm")
    A=rc.matrix(2,2,N)
    R,piv,_=rc._reduce(A)
    K=rc._kernel(R,piv)
    if len(piv)!=1 or K["cols"]!=1:
        raise ArithmeticError("expected rank-one nilpotent")
    # im N=ker N by N^2=0 and rank-nullity.
    image=rc.matrix(2,1,[[row[piv[0]]] for row in A["entries"]])
    if rc._mul(A,image)!=rc._zeros(2,1):
        raise ArithmeticError("image not in kernel")
    return {"schema":"legendre-nilpotent-monodromy/v1","cusp":cusp,
            "base_change_degree":cover,"monodromy":T,"unipotent_action":U,
            "logarithm":N,"weight_zero_basis":rc._packed(image),
            "weight_one_basis":rc._packed(K),"weight_dimensions":[1,1,2],
            "center_weight":1,"scope":"monodromy weight filtration on a two-dimensional model; not a full limiting mixed Hodge structure"}


def verify_degeneration(cusp,c):
    try:
        return _same(c,degeneration(cusp))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
