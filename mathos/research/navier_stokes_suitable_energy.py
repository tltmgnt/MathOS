"""Localized periodic energy identities and conditional suitable-limit tools.

Exact Fourier-time arithmetic; a finite polynomial balance is not a
suitability proof. In particular spectral Galerkin leakage is retained.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_nonlocal_pressure as p
from mathos.research import navier_stokes_weak_compactness as w
from mathos.research.navier_stokes_partial_regularity import _root_upper


def _component(v,i):
    return {key:a[i] for key,a in v.items() if a[i]!=ns._Z}


def _sum(*fields):
    out={}
    for f in fields:
        for key,a in f.items():
            p._add(out,key,a)
    return out


def _scale(f,b):
    return {key:ns._scale(a,b) for key,a in f.items() if b and a!=ns._Z}


def _derivative(f,i):
    if i==0:
        return {(k,j-1):ns._scale(a,j) for (k,j),a in f.items() if j}
    return {key:ns._i(ns._scale(a,key[0][i-1])) for key,a in f.items()
            if key[0][i-1]}


def _laplace(f):
    return {key:ns._scale(a,-ns._norm(key[0])) for key,a in f.items()
            if ns._norm(key[0])}


def _integrate(f,T):
    return sum((a[0]*T**(j+1)/(j+1) for (k,j),a in f.items() if k==ns._K0),Q(0))


def _at(f,t):
    return sum((a[0]*t**j for (k,j),a in f.items() if k==ns._K0),Q(0))


def _dot(u,v):
    return _sum(*(p._product(a,b) for a,b in zip(u,v)))


def _components(v):
    return [_component(v,i) for i in range(3)]


def _gradient(v):
    return [_derivative(a,i) for a in v for i in (1,2,3)]


def _abs_bound(f,T):
    return sum(((abs(a)+abs(b))*T**j for (k,j),(a,b) in f.items()),Q(0))


def local_energy(velocity,cutoff_root,viscosity,horizon,galerkin_cutoff=None):
    """Exact local energy identity with nonnegative weight phi=chi^2.

    If a cube is supplied, split the full residual into resolved and
    discarded parts; require the velocity itself to lie in that cube.
    """
    nu,T=map(rational,(viscosity,horizon))
    if min(nu,T)<=0:
        raise ValueError("positive viscosity and horizon required")
    v=local._read(velocity)
    chi=p._scalar(cutoff_root)
    phi=p._product(chi,chi)
    u=_components(v)
    e=_scale(_dot(u,u),Q(1,2))
    pressure,_=p._pressure(v)
    r=local._residual(v,nu)
    weighted=p._product(phi,e)
    start,end=_at(weighted,Q(0)),_at(weighted,T)
    diss=nu*_integrate(p._product(phi,_dot(_gradient(u),_gradient(u))),T)
    linear=_integrate(p._product(e,_sum(_derivative(phi,0),
                                        _scale(_laplace(phi),nu))),T)
    flux=_integrate(p._product(_sum(e,pressure),
                              _dot(u,[_derivative(phi,i) for i in (1,2,3)])),T)
    work=_integrate(p._product(phi,_dot(u,_components(r))),T)
    if min(start,end,diss)<0 or end-start+diss!=linear+flux+work:
        raise ArithmeticError("local energy identity failed")
    split=None
    if galerkin_cutoff is not None:
        N=galerkin_cutoff
        if type(N) is not int or N<0 or any(max(map(abs,k))>N for k,j in v):
            raise ValueError("velocity must lie inside the natural Galerkin cube")
        lo={key:a for key,a in r.items() if max(map(abs,key[0]))<=N}
        hi={key:a for key,a in r.items() if max(map(abs,key[0]))>N}
        low=_integrate(p._product(phi,_dot(u,_components(lo))),T)
        high=_integrate(p._product(phi,_dot(u,_components(hi))),T)
        weighted_u=[p._product(phi,a) for a in u]
        high_u=[{key:z for key,z in f.items() if max(map(abs,key[0]))>N}
                for f in weighted_u]
        H=sum((p._norm(f,T,0) for f in high_u),Q(0))
        R=w._pair(hi,hi,T)
        if low+high!=work or high**2>H*R:
            raise ArithmeticError("Galerkin defect split failed")
        split={"cutoff":N,"resolved_residual":local._pack(lo),
               "discarded_residual":local._pack(hi),
               "resolved_work":pack(low),"discarded_work":pack(high),
               "high_weighted_velocity_l2_squared":pack(H),
               "discarded_residual_l2_squared":pack(R),
               "discarded_work_squared_upper":pack(H*R),
               "scope":"exact_galerkin_polynomial" if not lo else "candidate_not_exact_galerkin"}
    return {"version":"ns-weighted-local-energy/v1","velocity":local._pack(v),
            "cutoff_root":p._pack(chi),"viscosity":pack(nu),"horizon":pack(T),
            "initial_weighted_energy":pack(start),"final_weighted_energy":pack(end),
            "weighted_viscous_dissipation":pack(diss),"linear_cutoff_work":pack(linear),
            "pressure_cubic_flux":pack(flux),"residual_work":pack(work),
            "balance_defect":pack(end-start+diss-linear-flux),
            "galerkin":split,"scope":"smooth_polynomial_identity"}


def verify_local_energy(velocity,cutoff_root,viscosity,horizon,galerkin_cutoff,c):
    try:
        return c==local_energy(velocity,cutoff_root,viscosity,horizon,galerkin_cutoff)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def dissipation_minorant(velocity,test,cutoff_root,horizon):
    """Dual lower bound for nonnegative weighted gradient energy.

    The test is fixed when passing to a weak gradient limit.
    """
    T=rational(horizon)
    if T<=0:
        raise ValueError("positive horizon required")
    v,z=local._read(velocity),local._read(test)
    chi=p._scalar(cutoff_root)
    phi=p._product(chi,chi)
    a,b=_gradient(_components(v)),_gradient(_components(z))
    energy=_integrate(p._product(phi,_dot(a,a)),T)
    cross=_integrate(p._product(phi,_dot(a,b)),T)
    reference=_integrate(p._product(phi,_dot(b,b)),T)
    difference=[_sum(x,_scale(y,-1)) for x,y in zip(a,b)]
    gap=_integrate(p._product(phi,_dot(difference,difference)),T)
    lower=2*cross-reference
    if gap<0 or energy-lower!=gap:
        raise ArithmeticError("weighted lower semicontinuity identity failed")
    return {"version":"ns-weighted-dissipation-dual/v1","velocity":local._pack(v),
            "test":local._pack(z),"cutoff_root":p._pack(chi),"horizon":pack(T),
            "weighted_gradient_squared":pack(energy),"cross_pairing":pack(cross),
            "test_gradient_squared":pack(reference),"dual_lower_bound":pack(lower),
            "nonnegative_gap":pack(gap)}


def verify_minorant(velocity,test,cutoff_root,horizon,c):
    try:
        return c==dissipation_minorant(velocity,test,cutoff_root,horizon)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def cubic_interpolation(difference_l2_squared,uniform_l10third_integral,bits=64):
    """Conditional L3^3 error from an L2^2 error and uniform L^(10/3) mass.

    uniform_l10third_integral bounds EACH field's spacetime integral.
    Holder interpolation gives integral |d|^3 <= D^(1/4)*(16 B)^(3/4).
    The power-of-two factor 16 safely exceeds 2^(10/3).
    """
    D,B=map(rational,(difference_l2_squared,uniform_l10third_integral))
    if min(D,B)<0 or type(bits) is not int or bits<1:
        raise ValueError("nonnegative integrals and positive precision required")
    fourth=D*(16*B)**3
    upper=_root_upper(_root_upper(fourth,2*bits),bits)
    return {"version":"ns-cubic-interpolation/v1","difference_l2_squared":pack(D),
            "individual_l10third_integral_bound":pack(B),"bits":bits,
            "difference_l3_integral_fourth_bound":pack(fourth),
            "difference_l3_integral_upper":pack(upper),
            "scope":"conditional_uniform_integral_hypotheses"}


def verify_interpolation(difference_l2_squared,uniform_l10third_integral,bits,c):
    try:
        return c==cubic_interpolation(difference_l2_squared,uniform_l10third_integral,bits)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def flux_stability(first,second,cutoff_root,horizon,bits=64):
    """Quantitative cubic and pressure flux stability for a smooth comparator.

    Pressure difference uses H^-2 against H^2; the other term uses
    spacetime L2 pressure and L2 velocity difference. No general Lp
    pressure estimate is inferred.
    """
    T=rational(horizon)
    if T<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive horizon and precision required")
    u,v=local._read(first),local._read(second)
    a,b=_components(u),_components(v)
    chi=p._scalar(cutoff_root)
    phi=p._product(chi,chi)
    grad=[_derivative(phi,i) for i in (1,2,3)]
    d=w._difference(u,v)
    D=w._pair(d,d,T)
    G=sum((_abs_bound(g,T) for g in grad),Q(0))
    pu,_=p._pressure(u)
    pv,_=p._pressure(v)
    dp=_sum(pu,_scale(pv,-1))
    A4=_integrate(p._product(_dot(a,a),_dot(a,a)),T)
    B4=_integrate(p._product(_dot(b,b),_dot(b,b)),T)
    A=_root_upper(A4,bits)
    B=_root_upper(B4,bits)
    # ||u|^2 u-|v|^2 v| <= (|u|^2+|u||v|+|v|^2)|u-v|
    cubic=G*(A+B+_root_upper(A*B,bits))*_root_upper(D,bits)/2
    pressure1=G*_root_upper(p._norm(pu,T,0),bits)*_root_upper(D,bits)
    test=_dot(b,grad)
    pressure2=_root_upper(w._scalar_negative_norm(dp,T),bits)*_root_upper(p._norm(test,T,2),bits)
    cubic_actual=_integrate(_scale(_sum(p._product(_dot(a,a),_dot(a,grad)),
                                        _scale(p._product(_dot(b,b),_dot(b,grad)),-1)),Q(1,2)),T)
    pressure_actual=_integrate(_sum(p._product(pu,_dot(a,grad)),
                                     _scale(p._product(pv,_dot(b,grad)),-1)),T)
    if abs(cubic_actual)>cubic or abs(pressure_actual)>pressure1+pressure2:
        raise ArithmeticError("flux stability bound failed")
    return {"version":"ns-local-flux-stability/v1","first":local._pack(u),
            "second":local._pack(v),"cutoff_root":p._pack(chi),"horizon":pack(T),"bits":bits,
            "velocity_l2_difference_squared":pack(D),"cutoff_gradient_bound":pack(G),
            "first_l4_integral":pack(A4),"second_l4_integral":pack(B4),
            "cubic_flux_difference":pack(cubic_actual),"cubic_flux_error_upper":pack(cubic),
            "pressure_flux_difference":pack(pressure_actual),
            "pressure_velocity_error_upper":pack(pressure1),
            "pressure_distribution_error_upper":pack(pressure2),
            "pressure_flux_error_upper":pack(pressure1+pressure2),
            "scope":"pairwise_smooth_comparator_not_general_suitability"}


def verify_flux_stability(first,second,cutoff_root,horizon,bits,c):
    try:
        return c==flux_stability(first,second,cutoff_root,horizon,bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
