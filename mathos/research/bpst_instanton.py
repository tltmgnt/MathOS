"""BPST instanton in regular gauge on Euclidean R^4.

Use [e_a,e_b]=epsilon_abc e_c, inner product -2 tr,
orientation dx0 dx1 dx2 dx3, self-dual 't Hooft symbols.
All curvature and covariant derivative checks are rational.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research.analytic_intervals import rational,pack
from mathos.research.homogeneous_gauge_flow import ZERO,dot,cross,add,scale
from mathos.research.polynomial_forms import _same


def eta(i,j):
    if i==j:
        return ZERO
    if i>j:
        return scale(eta(j,i),-1)
    if j==3:
        return tuple(Q(int(a==i)) for a in range(3))
    return cross(tuple(Q(int(a==i)) for a in range(3)),
                 tuple(Q(int(a==j)) for a in range(3)))


def _star(i,j):
    k,l=[a for a in range(4) if a not in (i,j)]
    w=(i,j,k,l)
    return k,l,(-1)**sum(w[a]>w[b] for a in range(4) for b in range(a+1,4))


def global_symbol_identity():
    """Verify the homogeneous quadratic curvature numerator identity.

    Values on e_i and e_i+e_j determine every coefficient of a
    homogeneous quadratic over Q by polarization.
    """
    basis=[tuple(Q(int(i==j)) for i in range(4)) for j in range(4)]
    samples=basis+[add(a,b) for a,b in combinations(basis,2)]
    for i,j in combinations(range(4),2):
        k,l,s=_star(i,j)
        if eta(i,j)!=scale(eta(k,l),s):
            raise ArithmeticError("global symbol duality failed")
        for x in samples:
            B=[]
            for h in (i,j):
                b=ZERO
                for p in range(4):
                    b=add(b,scale(eta(h,p),x[p]))
                B.append(b)
            rhs=add(add(scale(eta(i,j),dot(x,x)),scale(B[1],x[i])),
                    scale(B[0],-x[j]))
            if cross(*B)!=rhs:
                raise ArithmeticError("global quadratic symbol identity failed")
    return {"schema":"bpst-quadratic-symbol/v1","quadratic_coefficients_per_pair":10,
            "pairs_checked":6,"global_curvature_numerator_identity":True,
            "global_symbol_self_duality":True}


def verify_symbol_identity(c):
    try:
        return _same(c,global_symbol_identity())
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def instanton(radius,point):
    rho=rational(radius)
    if rho<=0 or type(point) is not list or len(point)!=4:
        raise ValueError("positive scale and four rational coordinates required")
    x=list(map(rational,point))
    d=sum(y*y for y in x)+rho*rho
    B=[]
    A=[]
    for i in range(4):
        v=ZERO
        for j in range(4):
            v=add(v,scale(eta(i,j),x[j]))
        B.append(v)
        A.append(scale(v,2/d))
    def derivative(i,j):
        return add(scale(eta(j,i),2/d),scale(B[j],-4*x[i]/d**2))
    def F(i,j):
        return add(add(derivative(i,j),scale(derivative(j,i),-1)),cross(A[i],A[j]))
    def DF(k,i,j):
        return add(scale(eta(i,j),16*rho*rho*x[k]/d**3),cross(A[k],F(i,j)))
    norm=Q(0)
    rows=[]
    for i,j in combinations(range(4),2):
        f=F(i,j)
        if f!=scale(eta(i,j),-4*rho*rho/d**2):
            raise ArithmeticError("BPST curvature identity failed")
        k,l,s=_star(i,j)
        if f!=scale(F(k,l),s):
            raise ArithmeticError("self-duality failed")
        norm+=dot(f,f)
        rows.append({"indices":[i,j],"curvature":list(map(pack,f))})
    for i,j,k in combinations(range(4),3):
        if add(add(DF(i,j,k),DF(j,k,i)),DF(k,i,j))!=ZERO:
            raise ArithmeticError("covariant Bianchi failed")
    for j in range(4):
        v=ZERO
        for i in range(4):
            v=add(v,DF(i,i,j))
        if v!=ZERO:
            raise ArithmeticError("Yang-Mills equation failed")
    if norm!=96*rho**4/d**4:
        raise ArithmeticError("curvature norm mismatch")
    return {"schema":"bpst-instanton/v1","scale":pack(rho),"point":list(map(pack,x)),
            "connection":[list(map(pack,a)) for a in A],"curvature":rows,
            "curvature_norm_squared":pack(norm),"energy_density":pack(norm/2),
            "self_dual":True,"bianchi":True,"yang_mills_equation":True,
            "global_symbol_certificate":global_symbol_identity(),
            "scope":"classical SU(2) BPST instanton on Euclidean R4; not a quantum construction"}


def verify_instanton(radius,point,c):
    try:
        return _same(c,instanton(radius,point))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
