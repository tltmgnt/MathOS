"""One-loop running coupling benchmark, not a nonperturbative RG theorem.

Use x=g^2, logarithmic energy scale s, and supplied b>0:
dx/ds=-b*x^2. All updates are exact rationals. The coefficient and
identification with the physical gauge coupling are not established here.
"""
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _parameters(coupling_squared,beta):
    x,b=map(rational,(coupling_squared,beta))
    if x<=0 or b<=0:
        raise ValueError("positive squared coupling and coefficient required")
    return x,b


def flow(coupling_squared,beta,log_scale_step):
    x,b=_parameters(coupling_squared,beta)
    s=rational(log_scale_step)
    den=1+b*x*s
    if den<=0:
        raise ValueError("one-loop pole reached or crossed")
    y=x/den
    return {"schema":"one-loop-running-coupling/v1","initial_squared_coupling":pack(x),
            "beta_coefficient":pack(b),"log_scale_step":pack(s),
            "final_squared_coupling":pack(y),"inverse_coupling_increment":pack(b*s),
            "infrared_pole_log_step":pack(-1/(b*x)),
            "scope":"supplied one-loop ODE only; not physical nonperturbative running"}


def verify_flow(coupling_squared,beta,log_scale_step,c):
    try:
        return _same(c,flow(coupling_squared,beta,log_scale_step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def compose(coupling_squared,beta,steps):
    x,b=_parameters(coupling_squared,beta)
    if type(steps) is not list:
        raise ValueError("logarithmic step list required")
    ts=list(map(rational,steps))
    from mathos.research.analytic_intervals import unpack
    y=x
    history=[]
    for s in ts:
        w=flow(y,b,s)
        y=unpack(w["final_squared_coupling"])
        history.append(w)
    total=flow(x,b,sum(ts))
    if unpack(total["final_squared_coupling"])!=y:
        raise ArithmeticError("RG semigroup mismatch")
    return {"schema":"one-loop-composition/v1","steps":history,"combined":total}


def verify_composition(coupling_squared,beta,steps,c):
    try:
        return _same(c,compose(coupling_squared,beta,steps))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def ultraviolet_modulus(coupling_squared,beta,tolerance):
    x,b=_parameters(coupling_squared,beta)
    e=rational(tolerance)
    if e<=0:
        raise ValueError("positive tolerance required")
    s=max(0,(1/e-1/x)/b)+1
    return {"schema":"one-loop-ultraviolet-modulus/v1","tolerance":pack(e),
            "sufficient_log_scale_step":pack(s),"flow":flow(x,b,s),
            "actual_gauge_beta_verified":False}


def verify_modulus(coupling_squared,beta,tolerance,c):
    try:
        return _same(c,ultraviolet_modulus(coupling_squared,beta,tolerance))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
