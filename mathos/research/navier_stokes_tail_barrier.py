"""Dynamic high-critical-tail barriers for smooth periodic NS.

Default low-frequency majorants follow from the unforced L2 energy law.
Tighter caller-supplied bounds are explicitly hypotheses, not evidence.
The scalar comparison and analytic continuation arguments are documented
in NS_CASCADE.md and are not formal PDE refinement.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research import navier_stokes_continuum as local
from mathos.research.navier_stokes_critical import _mean_zero,_homogeneous
from mathos.research.navier_stokes_concentration import _cutoff,_split,_energy


def barrier(initial,viscosity,cutoff,eta,*,horizon=None,low_squared=None,forcing=None):
    """Test an invariant high X_-1 tail bound on a smooth solution interval.

    If eta<nu/9, while a_H<=eta the inequality is
    a_H' <= F-gamma*a_H, with gamma=delta*(N+1)^2/2-18*L^2/delta.
    Here L^2 bounds the squared low X_0 norm and F bounds the high
    critical norm of the low-low interaction, uniformly in time.
    """
    f=_mean_zero(local._initial(initial))
    n=_cutoff(cutoff)
    nu,eta=map(rational,(viscosity,eta))
    T=None if horizon is None else rational(horizon)
    if nu<=0 or eta<=0 or (T is not None and T<0):
        raise ValueError("positive viscosity and barrier, nonnegative duration required")
    energy=_energy(f)
    count=(2*n+1)**3-1
    natural_L2=6*count*energy
    L2=natural_L2 if low_squared is None else rational(low_squared)
    if L2<0:
        raise ValueError("nonnegative low norm majorant required")
    hypotheses=[]
    if L2<natural_L2:
        hypotheses.append("uniform_low_velocity_squared_bound")
    natural_F=3*L2
    F=natural_F if forcing is None else rational(forcing)
    if F<0:
        raise ValueError("nonnegative forcing majorant required")
    if F<natural_F:
        hypotheses.append("uniform_low_low_high_critical_forcing_bound")
    a=_homogeneous(_split(f,n)[1],-1)
    delta=nu/3-3*eta
    gamma=None
    growth=None
    finite=None
    invariant=False
    if delta>0:
        gamma=delta*(n+1)**2/2-18*L2/delta
        invariant=a<eta and gamma>=0 and F<=gamma*eta
        growth=F+max(Fraction(0),-gamma)*eta
        finite=None if T is None else a+T*growth
    passed=invariant or (delta>0 and a<eta and finite is not None and finite<eta)
    return {"version":"ns-dynamic-tail-barrier/v1","initial":local._pack(f),
            "viscosity":pack(nu),"cutoff":n,"eta":pack(eta),
            "horizon":None if T is None else pack(T),
            "initial_high_critical":pack(a),"initial_l2_squared":pack(energy),
            "low_mode_count":count,"energy_low_squared_bound":pack(natural_L2),
            "low_squared_bound":pack(L2),"low_low_high_forcing_bound":pack(F),
            "unverified_hypotheses":hypotheses,"dissipation_margin":pack(delta),
            "comparison_decay":None if gamma is None else pack(gamma),
            "comparison_growth":None if growth is None else pack(growth),
            "finite_time_bound":None if finite is None else pack(finite),
            "invariant_barrier":invariant,
            "status":"barrier_conditions_met" if passed else "inconclusive",
            "scope":"conditional_on_smooth_interval"}


def verify(initial,viscosity,cutoff,eta,c,*,horizon=None,low_squared=None,forcing=None):
    try:
        return c==barrier(initial,viscosity,cutoff,eta,horizon=horizon,
                          low_squared=low_squared,forcing=forcing)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
