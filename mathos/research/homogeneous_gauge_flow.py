"""Spatially homogeneous SU(2) Yang-Mills gradient flow on flat tori.

Use an orthonormal Lie algebra basis with [e_i,e_j]=epsilon_ijk e_k
and inner product -2 tr in the fundamental representation.
Energy per unit volume is (1/2) sum_{i<j}|[A_i,A_j]|^2.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same

ZERO=(Q(0),)*3


def dot(a,b):
    return sum((x*y for x,y in zip(a,b)),Q(0))


def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(a,s):
    return tuple(s*x for x in a)


def _read(rows):
    if type(rows) is not list or not 2<=len(rows)<=4 or any(type(v) is not list or len(v)!=3 for v in rows):
        raise ValueError("2..4 constant Lie algebra vectors required")
    return [tuple(map(rational,v)) for v in rows]


def _gradient(A):
    return [tuple(sum((dot(b,b)*a[k]-dot(a,b)*b[k] for b in A),Q(0)) for k in range(3)) for a in A]


def _energy(A):
    return sum((dot(cross(a,b),cross(a,b))/2 for i,a in enumerate(A) for b in A[i+1:]),Q(0))


def _record(A):
    return [list(map(pack,a)) for a in A]


def snapshot(rows):
    A=_read(rows)
    G=_gradient(A)
    V=[scale(g,-1) for g in G]
    energy=_energy(A)
    dissipation=sum(dot(g,g) for g in G)
    derivative=Q(0)
    F=[]
    for i,a in enumerate(A):
        for j in range(i+1,len(A)):
            b=A[j]
            f=cross(a,b)
            df=add(cross(V[i],b),cross(a,V[j]))
            derivative+=dot(f,df)
            F.append({"indices":[i,j],"curvature":list(map(pack,f)),"curvature_derivative":list(map(pack,df))})
    for i,a in enumerate(A):
        for j in range(i+1,len(A)):
            for k in range(j+1,len(A)):
                b,c=A[j],A[k]
                if add(add(cross(a,cross(b,c)),cross(b,cross(c,a))),cross(c,cross(a,b)))!=ZERO:
                    raise ArithmeticError("Bianchi identity failed")
    if derivative!=-dissipation or sum(dot(a,g) for a,g in zip(A,G))!=4*energy:
        raise ArithmeticError("energy identity failed")
    return {"schema":"homogeneous-su2-yang-mills/v1","connection":_record(A),"curvatures":F,
            "negative_gradient":_record(V),"energy_density":pack(energy),
            "energy_derivative":pack(derivative),"gradient_norm_squared":pack(dissipation),
            "stationary":not dissipation,"scope":"constant connection on a flat torus, classical Yang-Mills gradient"}


def verify_snapshot(rows,c):
    try:
        return _same(c,snapshot(rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def isotropic(amplitude,time,bits=64):
    a,t=map(rational,(amplitude,time))
    if t<0 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("nonnegative time and precision 24..128 required")
    g=Grid(bits)
    b=a*a/(1+4*a*a*t)
    # A_j=q(t)e_j for j=1,2,3; q'=-2q^3.
    q=_sqrt(g,b)
    if a<0:
        q=g.neg(q)
    return {"schema":"isotropic-su2-flow/v1","initial_amplitude":pack(a),"time":pack(t),
            "amplitude_interval":list(map(pack,q)),"amplitude_squared":pack(b),
            "energy_density":pack(3*b*b/2),"energy_derivative":pack(-12*b**3),
            "curvature_norm_squared":pack(3*b*b),
            "scope":"exact homogeneous SU(2) flow on the flat three-torus"}


def verify_isotropic(amplitude,time,bits,c):
    try:
        return _same(c,isotropic(amplitude,time,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def covariant_laplacian(rows,vector):
    A=_read(rows)
    if type(vector) is not list or len(vector)!=3:
        raise ValueError("Lie algebra vector required")
    v=tuple(map(rational,vector))
    w=ZERO
    for a in A:
        w=add(w,scale(cross(a,cross(a,v)),-1))
    energy=sum(dot(cross(a,v),cross(a,v)) for a in A)
    if dot(v,w)!=energy:
        raise ArithmeticError("covariant energy mismatch")
    return {"schema":"homogeneous-covariant-laplacian/v1","connection":_record(A),
            "vector":list(map(pack,v)),"image":list(map(pack,w)),"quadratic_form":pack(energy),
            "covariantly_constant":not energy}


def verify_laplacian(rows,vector,c):
    try:
        return _same(c,covariant_laplacian(rows,vector))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
