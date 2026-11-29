"""Two-loop pure SU(N) running-coupling comparison.

x=g^2/(16*pi^2), s=log(mu/mu0):
  x'=-B*x^2-C*x^3+r(s), |r(s)|<=K*x^4.
B=22N/3 and C=68N^2/3 are the classical pure-gauge two-loop
coefficients in this normalization, not derived from the lattice.
All conclusions are conditional on a positive solution and the
supplied remainder bound on the represented ultraviolet interval.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.polynomial_forms import _same


def trajectory(group_rank,initial,remainder,steps):
    if type(group_rank) is not int or not 2<=group_rank<=16:
        raise ValueError("SU(N), 2<=N<=16 required")
    x,K=map(rational,(initial,remainder))
    if x<=0 or K<0 or type(steps) is not list or not 1<=len(steps)<=256:
        raise ValueError("positive initial coupling, nonnegative remainder and 1..256 steps required")
    ts=list(map(rational,steps))
    if min(ts)<0:
        raise ValueError("nonnegative ultraviolet steps required")
    B,C=Q(22*group_rank,3),Q(68*group_rank**2,3)
    # y=1/x: B+C/y-K/y^2 <= y' <= B+C/y+K/y^2.
    # B-K*x0^2>0 ensures that x cannot exceed x0.
    floor=B-K*x*x
    if floor<=0:
        raise ValueError("remainder too large for positive drift certificate")
    l=h=1/x
    time=Q(0)
    rows=[]
    grid=Grid(64)
    for dt in ts:
        # y is increasing; upper endpoint follows from y>=l.
        new_h=h+dt*(B+C/l+K/l**2)
        # For the entire step y<=new_h, y>=l.
        new_l=l+dt*max(floor,B+C/new_h-K/l**2)
        if not l<=new_l<=new_h or h>new_h:
            raise ArithmeticError("inverse coupling enclosure failed")
        time+=dt
        low,high=grid.box(new_l,new_h)
        l,h=max(l,low,1/x+floor*time),high
        rows.append({"log_scale":pack(time),"step":pack(dt),
                     "inverse_coupling_interval":list(map(pack,(l,h))),
                     "coupling_interval":list(map(pack,(1/h,1/l))),
                     "one_loop_upper":pack(1/(1/x+floor*time))})
    return {"schema":"conditional-two-loop-suN-rg/v1","group_rank":group_rank,
            "initial_normalized_coupling":pack(x),"remainder_coefficient":pack(K),
            "one_loop_coefficient":pack(B),"two_loop_coefficient":pack(C),
            "inverse_coupling_drift_lower":pack(floor),"trajectory":rows,
            "physical_remainder_established":False,
            "scope":"conditional perturbative differential inequality; no nonperturbative beta-function derivation"}


def verify_trajectory(group_rank,initial,remainder,steps,c):
    try:
        return _same(c,trajectory(group_rank,initial,remainder,steps))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def ultraviolet(group_rank,initial,remainder,tolerance):
    x,e=map(rational,(initial,tolerance))
    if e<=0:
        raise ValueError("positive tolerance required")
    a=trajectory(group_rank,x,remainder,[0])
    from mathos.research.analytic_intervals import unpack
    B=unpack(a["inverse_coupling_drift_lower"])
    t=max(Q(0),(1/e-1/x)/B)
    c=trajectory(group_rank,x,remainder,[t])
    if unpack(c["trajectory"][-1]["coupling_interval"][1])>e:
        raise ArithmeticError("ultraviolet tolerance bound failed")
    return {"schema":"conditional-two-loop-ultraviolet-modulus/v1",
            "tolerance":pack(e),"sufficient_log_scale":pack(t),"certificate":c}


def verify_ultraviolet(group_rank,initial,remainder,tolerance,c):
    try:
        return _same(c,ultraviolet(group_rank,initial,remainder,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
