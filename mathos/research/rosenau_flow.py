"""Rosenau ancient Ricci flow on the two-sphere, cylindrical coordinates.

For s=-t>0, g=u(dx^2+dtheta^2), theta of period 4*pi,
u=sinh(s)/(cosh(x)+cosh(s)). Smooth caps at x=+/-infinity.
Classical smooth extension and geometric interpretation are documented.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.polynomial_forms import _same


def _hyper(g,x):
    a,b=g.exp(g.box(x)),g.exp(g.box(-x))
    return g.scale_by(g.sub(a,b),Q(1,2)),g.scale_by(g.add(a,b),Q(1,2))


def snapshot(remaining,position=0,bits=64):
    s,x=map(rational,(remaining,position))
    if not Q(1,1000)<=s<=16 or abs(x)>16 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("remaining time in [1/1000,16], |x|<=16 and bits 24..128 required")
    g=Grid(bits)
    S,C=_hyper(g,s)
    Y,X=_hyper(g,x)
    X=g.box(max(1,X[0]),X[1])
    C=g.box(max(1,C[0]),C[1])
    if S[0]<=0:
        raise ArithmeticError("positive sinh enclosure unresolved")
    d=g.add(X,C)
    u=g.div(S,d)
    num=g.add(g.box(1),g.mul(C,X))
    dt=g.neg(g.div(num,g.square(d)))
    logxx=g.sub(g.div(g.square(Y),g.square(d)),g.div(X,d))
    residual=g.sub(dt,logxx)
    if not residual[0]<=0<=residual[1]:
        raise ArithmeticError("Ricci evolution residual failed")
    K=g.div(num,g.scale_by(g.mul(S,d),2))
    kmin=g.div(g.box(1),g.scale_by(S,2))
    kmax=g.div(C,g.scale_by(S,2))
    # u/s divided by round limiting conformal factor 1/(1+cosh x).
    # Ratio increases from 2*sinh(s)/(s*(1+cosh s)) at x=0
    # to sinh(s)/s at either cap.
    upper=g.scale_by(S,1/s)
    lower=g.div(g.scale_by(upper,2),g.add(g.box(1),C))
    # s*K is bounded by s/(2*sinh s) and s*coth(s)/2.
    kl=g.scale_by(kmin,s)
    ku=g.scale_by(kmax,s)
    # Exact uniform deviation from the round limit; interval upper bounds.
    err=max(Q(0),1-lower[0],upper[1]-1)
    scaled_curvature_error=max(Q(0),Q(1,2)-kl[0],ku[1]-Q(1,2))
    # At fixed |x|, 1-u=(cosh x+exp(-s))/(cosh x+cosh s).
    cylinder=g.div(g.add(X,g.exp(g.box(-s))),d)
    return {"schema":"rosenau-ancient-ricci/v1","remaining_time":pack(s),
            "cylinder_position":pack(x),"conformal_factor":list(map(pack,u)),
            "time_derivative":list(map(pack,dt)),"log_hessian":list(map(pack,logxx)),
            "pde_residual":list(map(pack,residual)),
            "gaussian_curvature":list(map(pack,K)),
            "global_curvature_bounds":[pack(kmin[0]),pack(kmax[1])],
            "rescaled_metric_relative_bounds":[pack(lower[0]),pack(upper[1])],
            "rescaled_round_error_upper":pack(err),
            "scaled_curvature_bounds":[pack(kl[0]),pack(ku[1])],
            "scaled_curvature_round_error_upper":pack(scaled_curvature_error),
            "local_cylinder_error_upper":pack(cylinder[1]),
            "area_over_8pi":pack(s),
            "scope":"explicit ancient two-dimensional Ricci flow; not general singularity classification"}


def verify_snapshot(remaining,position,bits,c):
    try:
        return _same(c,snapshot(remaining,position,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
