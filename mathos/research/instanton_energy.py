"""Four-dimensional self-dual energy algebra and BPST concentration.

Energy convention: E=1/2 integral |F|^2 with Lie inner product -2 tr.
For the BPST solution the total energy is 8*pi^2 and the signed
charge is +1. Local algebra alone never implies integrality.
"""
from fractions import Fraction as Q
from itertools import combinations
from mathos.research.analytic_intervals import rational,pack
from mathos.research.homogeneous_gauge_flow import dot,add,scale
from mathos.research.bpst_instanton import _star
from mathos.research.polynomial_forms import _same


def duality(rows):
    pairs=list(combinations(range(4),2))
    if type(rows) is not list or len(rows)!=6 or any(type(v) is not list or len(v)!=3 for v in rows):
        raise ValueError("six Lie vectors in lexicographic wedge order required")
    F=dict(zip(pairs,[tuple(map(rational,v)) for v in rows]))
    norm=Q(0)
    charge=Q(0)
    plus=Q(0)
    minus=Q(0)
    for (i,j),v in F.items():
        k,l,s=_star(i,j)
        w=scale(F[k,l],s)
        p=scale(add(v,w),Q(1,2))
        m=scale(add(v,scale(w,-1)),Q(1,2))
        norm+=dot(v,v)
        charge+=dot(v,w)
        plus+=dot(p,p)
        minus+=dot(m,m)
    if norm!=plus+minus or charge!=plus-minus or norm<abs(charge):
        raise ArithmeticError("duality energy identity failed")
    return {"schema":"su2-pointwise-topological-energy/v1",
            "curvature":[list(map(pack,F[p])) for p in pairs],
            "energy_density":pack(norm/2),"signed_charge_density_times_8pi_squared":pack(charge/2),
            "self_dual_norm_squared":pack(plus),"anti_self_dual_norm_squared":pack(minus),
            "topological_energy_lower_bound":pack(abs(charge)/2),
            "energy_excess":pack(min(plus,minus)),
            "self_dual":not minus,"anti_self_dual":not plus,
            "global_integrality_certified":False}


def verify_duality(rows,c):
    try:
        return _same(c,duality(rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def concentration(scale_radius,ball_radius,lipschitz=1):
    rho,R,L=map(rational,(scale_radius,ball_radius,lipschitz))
    if rho<=0 or R<0 or L<0:
        raise ValueError("positive instanton scale, nonnegative ball radius and Lipschitz constant required")
    z=R*R/(R*R+rho*rho)
    inside=z*z*(3-2*z)
    tail=(1-z)**2*(1+2*z)
    if inside+tail!=1 or min(inside,tail)<0:
        raise ArithmeticError("radial energy identity failed")
    # Probability measure dmu=|F|^2 dx/(16*pi^2).
    # E_mu[|x|^2]=2*rho^2, hence W1(mu,delta_0)<=2*rho.
    # For |f|<=1, also split at radius R for L*R+2*tail.
    moment=2*rho*rho
    error=min(2*L*rho,L*R+2*tail,Q(2))
    # Centered ball: sup |F|^2=96/rho^4. Scale invariant
    # curvature estimate valid for R<=rho, using inside>=z^2.
    local=None
    if R<=rho:
        if R**4*96/rho**4>384*inside:
            raise ArithmeticError("centered small-ball curvature estimate failed")
        local=pack(384*inside)
    return {"schema":"bpst-energy-concentration/v1","scale":pack(rho),
            "ball_radius":pack(R),"lipschitz":pack(L),
            "total_energy_over_8pi_squared":pack(1),"signed_instanton_charge":1,
            "energy_fraction_inside":pack(inside),"energy_fraction_outside":pack(tail),
            "second_radial_moment":pack(moment),"wasserstein_one_upper":pack(2*rho),
            "bounded_lipschitz_error_upper":pack(error),
            "peak_curvature_norm_squared":pack(96/rho**4),
            "centered_R4_curvature_upper":local,
            "scope":"explicit centered BPST family; no general Uhlenbeck compactness or epsilon regularity theorem"}


def verify_concentration(scale_radius,ball_radius,lipschitz,c):
    try:
        return _same(c,concentration(scale_radius,ball_radius,lipschitz))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
