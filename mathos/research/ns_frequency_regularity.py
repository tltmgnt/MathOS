"""Vorticity Wiener continuation and exact frequency-localized energy.

The continuation criterion is conditional on an actual strong solution
and a uniform time integral of its vorticity Wiener norm. Polynomial
candidate diagnostics do not establish this integral for the solution.
"""
from fractions import Fraction
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_vorticity as vort
from mathos.research.critical_fourier import _l1,_shell
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def vorticity_bound(rows,horizon):
    T=rational(horizon)
    if T<=0:
        raise ValueError("positive horizon required")
    u=local._read(rows)
    w=vort._curl(u)
    grad=sum((sum(map(abs,k))*_l1(v)*T**(j+1)/(j+1)
              for (k,j),v in u.items()),Fraction(0))
    curl=sum((_l1(v)*T**(j+1)/(j+1) for (k,j),v in w.items()),Fraction(0))
    if grad>3*curl:
        raise ArithmeticError("Biot-Savart majorant failed")
    return {"schema":"ns-vorticity-wiener-candidate/v1","field":local._pack(u),
            "horizon":pack(T),"vorticity":local._pack(w),
            "gradient_sup_integral_majorant":pack(grad),
            "vorticity_wiener_integral_majorant":pack(curl),
            "gradient_from_vorticity_upper":pack(3*curl),
            "actual_solution_bound":False}


def verify_vorticity(rows,horizon,c):
    try:
        return _same(c,vorticity_bound(rows,horizon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def continuation(initial_gradient_squared,vorticity_integral):
    E,W=map(rational,(initial_gradient_squared,vorticity_integral))
    if min(E,W)<0:
        raise ValueError("nonnegative bounds required")
    # E' <= 2 ||grad u||_infty E <= 6 ||omega||_X0 E.
    return {"schema":"ns-conditional-vorticity-continuation/v1",
            "initial_gradient_squared":pack(E),"vorticity_integral_bound":pack(W),
            "gronwall_exponent":pack(6*W),"dyadic_exponent":(12*W).__ceil__(),
            "gradient_squared_bound":"initial_gradient_squared * 2^dyadic_exponent",
            "status":"conditional_continuation_only","actual_solution_integral_verified":False}


def verify_continuation(initial_gradient_squared,vorticity_integral,c):
    try:
        return _same(c,continuation(initial_gradient_squared,vorticity_integral))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def shell_energy(rows,viscosity,horizon,shell):
    """Exact integrated shell energy including full nonlinear transfer and residual."""
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0 or type(shell) is not int or shell< -1:
        raise ValueError("positive viscosity/horizon and valid shell required")
    u=local._read(rows)
    v={key:z for key,z in u.items() if _shell(key[0])==shell}
    N=local._bilinear(u,u)
    r=local._residual(u,nu)
    start=vort._end_norm(v,Fraction(0))/2
    end=vort._end_norm(v,T)/2
    diss=nu*vort._pair(v,v,T,True)
    transfer=vort._pair(v,N,T)
    work=vort._pair(v,r,T)
    if end-start+diss+transfer!=work:
        raise ArithmeticError("shell energy balance failed")
    return {"schema":"ns-shell-energy/v1","field":local._pack(u),"shell":shell,
            "viscosity":pack(nu),"horizon":pack(T),"initial_energy":pack(start),
            "final_energy":pack(end),"dissipation":pack(diss),
            "nonlinear_transfer":pack(transfer),"residual_work":pack(work),
            "scope":"Fourier-time candidate, not an actual solution certificate"}


def verify_shell(rows,viscosity,horizon,shell,c):
    try:
        return _same(c,shell_energy(rows,viscosity,horizon,shell))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
