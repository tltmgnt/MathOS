"""Exact Riemannian jets from globally positive polynomial coframes on R^n.

The coframe E is upper triangular with unit diagonal, hence g=E^T E
is positive definite everywhere. Curvature is evaluated at a rational
point, including analytic first/second metric derivatives. No assertion
of completeness, general atlas gluing or curvature bounds from samples.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research import polynomial_forms as pf


def _sum(xs):
    return sum(xs,Fraction(0))


def _eval(p,x,indices=()):
    result=Fraction(0)
    for (e,w),c in p.items():
        ex=list(e)
        for i in indices:
            c*=ex[i]
            ex[i]-=1
            if not c:
                break
        if c:
            for a,b in zip(x,ex):
                c*=a**b
            result+=c
    return result


def _mm(a,b):
    n=len(a)
    return [[_sum(a[i][k]*b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def _transpose(a):
    return [list(r) for r in zip(*a)]


def _pack(x):
    return [_pack(y) for y in x] if isinstance(x,list) else pack(x)


def _metric(n,rows):
    if type(n) is not int or n<1 or type(rows) is not list or len(rows)!=n or any(
            type(row) is not list or len(row)!=n for row in rows):
        raise ValueError("positive square coframe required")
    E=[[pf._read(n,0,p) for p in row] for row in rows]
    one={((0,)*n,()):Fraction(1)}
    if any(E[i][i]!=one or any(E[i][j] for j in range(i)) for i in range(n)):
        raise ValueError("coframe must be upper triangular with unit diagonal")
    G=[[{} for _ in range(n)] for _ in range(n)]
    for i in range(n):
        for j in range(n):
            for k in range(n):
                G[i][j]=pf._add(G[i][j],pf._wedge(E[k][i],E[k][j]))
    return E,G


def geometry(n,rows,point,scalar=None):
    E,G=_metric(n,rows)
    if type(point) is not list or len(point)!=n:
        raise ValueError("point dimension mismatch")
    x=list(map(rational,point))
    I=range(n)
    g=[[_eval(p,x) for p in row] for row in G]
    e=[[_eval(p,x) for p in row] for row in E]
    invE=[[Fraction(int(i==j)) for j in I] for i in I]
    for i in reversed(I):
        for j in range(i+1,n):
            invE[i][j]=-_sum(e[i][k]*invE[k][j] for k in range(i+1,j+1))
    gi=_mm(invE,_transpose(invE))
    if _mm(g,gi)!=[[int(i==j) for j in I] for i in I]:
        raise ArithmeticError("metric inverse identity failed")
    dg=[[[_eval(G[i][j],x,(a,)) for j in I] for i in I] for a in I]
    ddg=[[[[_eval(G[i][j],x,(a,b)) for j in I] for i in I] for b in I] for a in I]
    dgi=[[[-v for v in row] for row in _mm(_mm(gi,dg[a]),gi)] for a in I]
    def S(i,j,l):
        return dg[i][j][l]+dg[j][i][l]-dg[l][i][j]
    def dS(a,i,j,l):
        return ddg[a][i][j][l]+ddg[a][j][i][l]-ddg[a][l][i][j]
    gamma=[[[_sum(gi[k][l]*S(i,j,l) for l in I)/2 for j in I] for i in I] for k in I]
    dgamma=[[[[_sum(dgi[a][k][l]*S(i,j,l)+gi[k][l]*dS(a,i,j,l)
                       for l in I)/2 for j in I] for i in I] for k in I] for a in I]
    for a,i,j in __import__("itertools").product(I,repeat=3):
        if gamma[a][i][j]!=gamma[a][j][i]:
            raise ArithmeticError("torsion-free identity failed")
        if dg[a][i][j]!=_sum(gamma[k][a][i]*g[k][j]+gamma[k][a][j]*g[i][k] for k in I):
            raise ArithmeticError("metric compatibility failed")
    # R^a_{b i j} = components of R(partial_i,partial_j)partial_b.
    R=[[[[dgamma[i][a][j][b]-dgamma[j][a][i][b]+
            _sum(gamma[a][i][k]*gamma[k][j][b]-gamma[a][j][k]*gamma[k][i][b] for k in I)
            for j in I] for i in I] for b in I] for a in I]
    lower=[[[[_sum(g[a][k]*R[k][b][i][j] for k in I)
              for j in I] for i in I] for b in I] for a in I]
    for a,b,i,j in __import__("itertools").product(I,repeat=4):
        v=lower[a][b][i][j]
        if (v!=-lower[b][a][i][j] or v!=-lower[a][b][j][i] or v!=lower[i][j][a][b]
                or v+lower[a][i][j][b]+lower[a][j][b][i]!=0):
            raise ArithmeticError("Riemann tensor symmetry failed")
    ric=[[_sum(R[a][b][a][j] for a in I) for j in I] for b in I]
    result={"schema":"polynomial-riemannian-jet/v1","dimension":n,
            "coframe":[[pf._record(p) for p in row] for row in E],"point":_pack(x),
            "metric":_pack(g),"inverse":_pack(gi),"christoffel":_pack(gamma),
            "riemann":_pack(R),"ricci":_pack(ric),
            "scalar_curvature":pack(_sum(gi[i][j]*ric[i][j] for i in I for j in I))}
    if scalar is not None:
        f=pf._read(n,0,scalar)
        grad=[_eval(f,x,(i,)) for i in I]
        hess=[[_eval(f,x,(i,j))-_sum(gamma[k][i][j]*grad[k] for k in I)
               for j in I] for i in I]
        result["scalar_function"]=pf._record(f)
        result["covariant_hessian"]=_pack(hess)
        result["laplace_beltrami"]=pack(_sum(gi[i][j]*hess[i][j] for i in I for j in I))
    return result


def verify(n,rows,point,scalar,c):
    try:
        return pf._same(c,geometry(n,rows,point,scalar))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
