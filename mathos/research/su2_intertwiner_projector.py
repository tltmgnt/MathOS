"""Exact SU(2) representation fusion and shared-link Haar projectors.

Labels are twice spin. Symmetric-power monomial bases are not normalized;
their diagonal Gram weights are products of reciprocal binomial coefficients.
"""
from fractions import Fraction as Q
from itertools import product
from math import comb, prod
from mathos.research.analytic_intervals import rational, pack
from mathos.research.polynomial_forms import _same


def fusion(a,b):
    if any(type(n) is not int or n<0 for n in (a,b)):
        raise ValueError("nonnegative integral highest weights required")
    return list(range(abs(a-b),a+b+1,2))


def multiplicities(labels):
    out={0:1}
    for n in labels:
        new={}
        for j,m in out.items():
            for k in fusion(j,n):
                new[k]=new.get(k,0)+m
        out=new
    return out


def _nullspace(matrix,n):
    A=[list(map(Q,row)) for row in matrix]
    pivots=[]
    for j in range(n):
        k=next((i for i in range(len(pivots),len(A)) if A[i][j]),None)
        if k is None:
            continue
        i=len(pivots)
        A[i],A[k]=A[k],A[i]
        v=A[i][j]
        A[i]=[x/v for x in A[i]]
        for k in range(len(A)):
            if k!=i and A[k][j]:
                v=A[k][j]
                A[k]=[x-v*y for x,y in zip(A[k],A[i])]
        pivots.append(j)
    basis=[]
    for j in range(n):
        if j not in pivots:
            v=[Q(0)]*n
            v[j]=Q(1)
            for i,k in enumerate(pivots):
                v[k]=-A[i][j]
            basis.append(v)
    return basis


def projector(labels):
    """Haar projector on the tensor product of symmetric powers.

    All factors are forward irreps; duals require the usual SU(2)
    self-duality identification before using this basis.
    """
    labels=list(labels)
    if (not labels or any(type(n) is not int or not 0<=n<=12 for n in labels)
            or prod(n+1 for n in labels)>128 or len(labels)>12):
        raise ValueError("bounded tensor dimension <=128 and labels 0..12 required")
    total=sum(labels)
    states=list(product(*(range(n+1) for n in labels)))
    zero=[j for j in states if 2*sum(j)==total]
    raised=[j for j in states if 2*sum(j)==total-2]
    index={j:i for i,j in enumerate(raised)}
    E=[[Q(0)]*len(zero) for _ in raised]
    for k,j in enumerate(zero):
        for i,x in enumerate(j):
            if x:
                v=j[:i]+(x-1,)+j[i+1:]
                E[index[v]][k]+=x
    gram=[Q(1,prod(comb(n,k) for n,k in zip(labels,j))) for j in zero]
    orth=[]
    def dot(a,b):
        return sum(g*x*y for g,x,y in zip(gram,a,b))
    for v in _nullspace(E,len(zero)):
        for u in orth:
            c=dot(v,u)/dot(u,u)
            v=[a-c*b for a,b in zip(v,u)]
        if dot(v,v)<=0:
            raise ArithmeticError("degenerate invariant basis")
        orth.append(v)
    norms=[dot(v,v) for v in orth]
    P=[[sum((v[i]*v[j]*gram[j]/n for v,n in zip(orth,norms)),Q(0))
        for j in range(len(zero))] for i in range(len(zero))]
    rank=multiplicities(labels).get(0,0)
    if len(orth)!=rank or sum(P[i][i] for i in range(len(zero)))!=rank:
        raise ArithmeticError("fusion rank mismatch")
    if any(sum(a*b for a,b in zip(row,v)) for row in E for v in orth):
        raise ArithmeticError("raising operator kernel mismatch")
    if any(P[i][j]*gram[i]!=P[j][i]*gram[j] for i in range(len(zero)) for j in range(len(zero))):
        raise ArithmeticError("weighted adjoint mismatch")
    if any(sum(P[i][k]*P[k][j] for k in range(len(zero)))!=P[i][j]
           for i in range(len(zero)) for j in range(len(zero))):
        raise ArithmeticError("idempotence mismatch")
    return {"schema":"su2-symmetric-power-haar-projector/v1","labels":labels,
            "tensor_dimension":len(states),"invariant_rank":rank,
            "fusion_multiplicities":[[k,v] for k,v in sorted(multiplicities(labels).items())],
            "zero_weight_basis":[list(j) for j in zero],"gram_diagonal":list(map(pack,gram)),
            "projector_zero_weight_block":[list(map(pack,row)) for row in P],
            "orthogonal_invariant_vectors":[list(map(pack,v)) for v in orth],
            "other_weight_blocks_zero":True,
            "scope":"exact invariant projector for bounded tensor products, not general spin foam RG closure"}


def verify_projector(labels,certificate):
    try:
        return _same(certificate,projector(labels))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def character_product(a,b,weight=1):
    """Normalized characters phi_n=chi_n/(n+1), with exact fusion weights."""
    w=rational(weight)
    if w<1:
        raise ValueError("weight >=1 required")
    rows=[(k,Q(k+1,(a+1)*(b+1))) for k in fusion(a,b)]
    norm=sum(c*w**k for k,c in rows)
    if sum(c for _,c in rows)!=1 or norm>w**(a+b):
        raise ArithmeticError("fusion majorant failed")
    return {"channels":[[k,pack(c)] for k,c in rows],
            "weighted_norm":pack(norm),"product_norm_upper":pack(w**(a+b))}
