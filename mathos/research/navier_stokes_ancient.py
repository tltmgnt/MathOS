"""Backward self-similar Euclidean polynomial profiles and restricted exclusions."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack
from mathos.research import navier_stokes_localized as p


def _steady(velocity,pressure):
    v,q=p._velocity(velocity),p.read(pressure)
    if any(k[0] for f in [*v,q] for k in f):
        raise ValueError("time-independent profile required")
    return v,q


def _trace(f,i,a):
    offset=[0]*4
    scales=[1]*4
    offset[i],scales[i]=a,0
    return p.affine(f,offset,scales)


def _compact_c2(v,R):
    # Zero extension across every face must match all normal jets
    # through degree two; tangential derivatives then match as well.
    for i in range(1,4):
        for sign in (-1,1):
            for f in v:
                for _ in range(3):
                    if _trace(f,i,sign*R):
                        return False
                    f=p.derivative(f,i)
    return True


def certify(velocity,pressure,viscosity,radius):
    """Check the stationary backward profile equation and localized balance.

    u(t,x)=(-t)^(-1/2) U(x/sqrt(-t)), t<0, with pressure
    (-t)^(-1) P(x/sqrt(-t)). Exact polynomial profiles can solve
    the PDE but nonzero global polynomial velocities are not in L^3.
    """
    nu,R=map(rational,(viscosity,radius))
    if min(nu,R)<=0:
        raise ValueError("positive viscosity and radius required")
    v,q=_steady(velocity,pressure)
    residual=p._residual(v,q,nu,profile=True)
    e,d,h,b,w=p._terms(v,q,nu,R,residual)
    phi=p._cutoff(R)
    drift=p.scale(p.mul(p._energy(v),p.add(*(
        p.mul(p.variable(j),p.derivative(phi,j)) for j in range(1,4)))),Q(1,2))
    E,D,H,B,W,A=(p.spatial(f,Q(0),R) for f in (e,d,h,b,w,drift))
    if D-E/2!=H+B+W+A:
        raise ArithmeticError("backward profile energy identity failed")
    compact=_compact_c2(v,R)
    nonzero=any(v)
    # A C2 compactly supported polynomial velocity cannot solve the
    # stationary profile equation even inside the cube (see proof in docs).
    if compact and nonzero and not any(residual):
        raise ArithmeticError("compact polynomial profile exclusion violated")
    return {"version":"ns-backward-polynomial-profile/v1",
            "velocity":[p.rows(f,True) for f in v],"pressure":p.rows(q,True),
            "viscosity":pack(nu),"radius":pack(R),
            "residual":[p.rows(f,True) for f in residual],
            "localized_energy":pack(E),"dissipation":pack(D),
            "cutoff_diffusion":pack(H),"pressure_velocity_flux":pack(B),
            "drift_flux":pack(A),"residual_work":pack(W),
            "profile_status":"exact_polynomial_profile" if not any(residual) else "nonzero_residual",
            "global_polynomial_L3":"excluded" if nonzero else "zero_velocity",
            "zero_extension_C2":compact,
            "compact_profile_exclusion":"excluded" if compact and nonzero else "not_applicable"}


def verify(velocity,pressure,viscosity,radius,c):
    try:
        return c==certify(velocity,pressure,viscosity,radius)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
