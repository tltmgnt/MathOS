"""Fubini-Study Kähler metric and Ricci form in an affine chart.

Use the potential log(1+|z|^2). The rational Hermitian matrix is
computed exactly; the analytic potential and Ricci formula are
classical dependencies. No arbitrary nonlinear Calabi-Yau solver.
"""
from fractions import Fraction as Q
from itertools import permutations
from mathos.research import kaehler_symbols as ks
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _det(A):
    n=len(A)
    out=ks.Z
    for p in permutations(range(n)):
        v=ks.ONE
        for i,j in enumerate(p):
            v=ks.mul(v,A[i][j])
        out=ks.add(out,ks.scale(v,(-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))))
    return out


def _matmul(A,B):
    n=len(A)
    C=[]
    for i in range(n):
        row=[]
        for j in range(n):
            z=ks.Z
            for k in range(n):
                z=ks.add(z,ks.mul(A[i][k],B[k][j]))
            row.append(z)
        C.append(row)
    return C


def _record(A):
    return [[list(map(pack,v)) for v in row] for row in A]


def geometry(point):
    if type(point) is not list or not 1<=len(point)<=5 or any(type(z) is not list or len(z)!=2 for z in point):
        raise ValueError("1..5 Gaussian rational chart coordinates required")
    z=[tuple(map(rational,w)) for w in point]
    n=len(z)
    s=1+sum(x*x+y*y for x,y in z)
    R=[[ks.mul(ks.conj(u),v) for v in z] for u in z]
    G=[[ks.scale(ks.add((s*int(i==j),0),ks.scale(R[i][j],-1)),1/s**2)
        for j in range(n)] for i in range(n)]
    H=[[ks.scale(ks.add((int(i==j),0),R[i][j]),s) for j in range(n)] for i in range(n)]
    ident=[[(Q(int(i==j)),Q(0)) for j in range(n)] for i in range(n)]
    det=_det(G)
    if det!=(1/s**(n+1),0) or _matmul(G,H)!=ident:
        raise ArithmeticError("Fubini-Study determinant or inverse failed")
    if any(G[i][j]!=ks.conj(G[j][i]) for i in range(n) for j in range(n)):
        raise ArithmeticError("Hermitian symmetry failed")
    # v*Gv >= ||v||^2/s^2 by Cauchy-Schwarz and s-|z|^2=1.
    # Ric=-partial barpartial log det G=(n+1)G.
    Ric=[[ks.scale(v,n+1) for v in row] for row in G]
    contraction=_matmul(H,Ric)
    expected=[[(Q((n+1)*int(i==j)),Q(0)) for j in range(n)] for i in range(n)]
    if contraction!=expected:
        raise ArithmeticError("Ricci contraction failed")
    return {"schema":"fubini-study-kaehler-einstein/v1","point":[list(map(pack,w)) for w in z],
            "metric":_record(G),"inverse":_record(H),"determinant":pack(det[0]),
            "positive_metric_lower_bound":pack(1/s**2),"ricci_form_coefficients":_record(Ric),
            "einstein_constant":n+1,"complex_scalar_contraction":n*(n+1),
            "kaehler_potential":"log(1+sum |z_j|^2)",
            "scope":"standard Fubini-Study metric on CP^n; complex Hermitian convention"}


def verify_geometry(point,c):
    try:
        return _same(c,geometry(point))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
