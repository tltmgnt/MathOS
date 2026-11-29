"""BPST punctured gauge transition and quantitative one-bubble convergence.

The singular gauge is obtained from the regular gauge by the unit
quaternion inverse of (x3+x0*i+x1*j+x2*k)/|x|. All adjoint and
Maurer-Cartan expressions are rational off the center.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research import bpst_instanton as bi
from mathos.research import instanton_energy as ie
from mathos.research.homogeneous_gauge_flow import ZERO,dot,cross,add,scale
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.polynomial_forms import _same


def _point(x):
    if type(x) is not list or len(x)!=4:
        raise ValueError("four rational coordinates required")
    return list(map(rational,x))


def _anti(i,j):
    return scale(bi.eta(i,j),-1) if i<3 and j<3 else bi.eta(i,j)


def transition(radius,point):
    rho=rational(radius)
    x=_point(point)
    u=dot(x,x)
    if rho<=0 or not u:
        raise ValueError("positive scale and point off the center required")
    d=u+rho*rho
    v=tuple(x[:3])
    s=x[3]
    def rotate(w):
        return scale(add(add(scale(w,s*s-dot(v,v)),scale(v,2*dot(v,w))),scale(cross(v,w),2*s)),1/u)
    def B(i,eta):
        w=ZERO
        for j in range(4):
            w=add(w,scale(eta(i,j),x[j]))
        return w
    P=[B(i,bi.eta) for i in range(4)]
    M=[B(i,_anti) for i in range(4)]
    h=-2*rho*rho/(u*d)
    A=[scale(w,h) for w in M]
    for i in range(4):
        # g A_regular g^-1 + g d(g^-1), with g=x/|x|.
        if rotate(P[i])!=M[i] or add(rotate(scale(P[i],2/d)),scale(M[i],-2/u))!=A[i]:
            raise ArithmeticError("punctured gauge transform failed")
    def derivative(k,i):
        dh=4*rho*rho*x[k]*(2*u+rho*rho)/(u*u*d*d)
        return add(scale(M[i],dh),scale(_anti(i,k),h))
    rows=[]
    norm=Q(0)
    for i,j in combinations(range(4),2):
        F=add(add(derivative(i,j),scale(derivative(j,i),-1)),cross(A[i],A[j]))
        if F!=rotate(scale(bi.eta(i,j),-4*rho*rho/d**2)):
            raise ArithmeticError("singular gauge curvature covariance failed")
        norm+=dot(F,F)
        rows.append({"indices":[i,j],"curvature":list(map(pack,F))})
    if norm!=96*rho**4/d**4:
        raise ArithmeticError("gauge invariant curvature norm failed")
    # This gauge is also Coulomb in the flat coordinates: the
    # antisymmetry of the symbols cancels the radial derivative.
    div=ZERO
    for i in range(4):
        div=add(div,derivative(i,i))
    if div!=ZERO:
        raise ArithmeticError("singular gauge Coulomb condition failed")
    return {"schema":"bpst-punctured-gauge/v1","scale":pack(rho),"point":list(map(pack,x)),
            "singular_connection":[list(map(pack,w)) for w in A],"curvature":rows,
            "curvature_norm_squared":pack(norm),"gauge_covariance":True,
            "coulomb_on_punctured_space":True,"global_smooth_gauge":False,
            "scope":"explicit regular-to-singular BPST gauge on punctured R4"}


def verify_transition(radius,point,c):
    try:
        return _same(c,transition(radius,point))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def defect(radius,center,limit_center,exclusion_radius):
    rho,R=map(rational,(radius,exclusion_radius))
    x,y=_point(center),_point(limit_center)
    displacement=sum(abs(a-b) for a,b in zip(x,y))
    delta=R-displacement
    if rho<=0 or delta<=0:
        raise ValueError("positive scale and exclusion radius exceeding center displacement required")
    c=ie.concentration(rho,delta)
    return {"schema":"bpst-one-bubble-defect/v1","scale":pack(rho),
            "center":list(map(pack,x)),"limit_center":list(map(pack,y)),
            "exclusion_radius":pack(R),"center_displacement_upper":pack(displacement),
            "distance_from_actual_center_lower":pack(delta),
            "outside_connection_component_norm_upper":pack(2*rho*rho/delta**3),
            "outside_first_derivative_component_norm_upper":pack(10*rho*rho/delta**4),
            "outside_curvature_norm_squared_upper":pack(96*rho**4/delta**8),
            "outside_energy_fraction_upper":c["energy_fraction_outside"],
            "normalized_energy_wasserstein_one_upper":pack(displacement+2*rho),
            "flat_limit_energy_over_8pi_squared":pack(0),
            "defect_atom_energy_over_8pi_squared":pack(1),
            "scope":"single translated BPST family as scale and center displacement tend to zero; no arbitrary bubble tree"}


def verify_defect(radius,center,limit_center,exclusion_radius,c):
    try:
        return _same(c,defect(radius,center,limit_center,exclusion_radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def rescale(radius,center,profile_point):
    rho=rational(radius)
    x,y=_point(center),_point(profile_point)
    if rho<=0:
        raise ValueError("positive scale required")
    p=[rho*t for t in y]
    a=bi.instanton(rho,p)
    b=bi.instanton(1,y)
    if ([[rho*unpack(v) for v in row] for row in a["connection"]]!=
            [[unpack(v) for v in row] for row in b["connection"]]
            or [[rho*rho*unpack(v) for v in row["curvature"]] for row in a["curvature"]]!=
            [[unpack(v) for v in row["curvature"]] for row in b["curvature"]]):
        raise ArithmeticError("parabolic spatial rescaling identity failed")
    return {"schema":"bpst-one-bubble-rescaling/v1","scale":pack(rho),
            "center":list(map(pack,x)),"physical_point":list(map(pack,[a+b for a,b in zip(x,p)])),
            "profile_point":list(map(pack,y)),"unit_profile":b,
            "exact_rescaling":True,"scope":"pullback by x=center+rho*y of a single BPST connection"}


def verify_rescale(radius,center,profile_point,c):
    try:
        return _same(c,rescale(radius,center,profile_point))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
