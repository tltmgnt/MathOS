"""Exact periodic elliptic variational certificates for -nu*u''+mu*u=f."""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.nonlinear_heat import _initial,_rows


def certify(forcing,approximation,viscosity,reaction):
    nu,mu=map(rational,(viscosity,reaction))
    if nu<=0 or mu<=0:
        raise ValueError("strict ellipticity and coercivity required")
    f,v=_initial(forcing),_initial(approximation)
    support=sorted({k for k,j in f.keys()|v.keys()})
    r,solution={},{}
    residual2=error2=energy_error=gradient_error2=energy=Fraction(0)
    for k in support:
        lam=mu+nu*k*k
        a,b=f.get((k,0),0),v.get((k,0),0)
        e=a-lam*b
        if e:
            r[k,0]=e
        if a:
            solution[k,0]=a/lam
        residual2+=e*e
        error2+=(e/lam)**2
        gradient_error2+=k*k*(e/lam)**2
        energy_error+=e*e/lam
        energy+=lam*b*b/2-a*b
    # J(v)-J(u)=1/2 a(v-u,v-u); positivity is strict on H^1.
    return {"version":"periodic-elliptic/v1","forcing":_rows(f),"approximation":_rows(v),
            "viscosity":pack(nu),"reaction":pack(mu),"solution":_rows(solution),
            "residual":_rows(r),"residual_l2_squared":pack(residual2),
            "l2_error_squared":pack(error2),"gradient_error_squared":pack(gradient_error2),
            "energy_error_squared":pack(energy_error),"energy_gap":pack(energy_error/2),
            "functional_at_approximation":pack(energy),"functional_minimum":pack(energy-energy_error/2),
            "coercivity_h1":pack(min(mu,nu)),
            "h1_error_squared_bound":pack(energy_error/min(mu,nu)),
            "status":"unique_variational_minimizer"}


def verify(forcing,approximation,viscosity,reaction,certificate):
    try:
        return certificate==certify(forcing,approximation,viscosity,reaction)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
