"""Frequency concentration diagnostics and conditional high-tail regularity.

A tail hypothesis is not evidence that a PDE trajectory satisfies it.
Only continuation_tail replays actual finite-interval enclosure evidence.
The analytic implications are documented, not end-to-end Lean proofs.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research.navier_stokes_critical import _mean_zero,_homogeneous


def _cutoff(n):
    if type(n) is not int or n<0:
        raise ValueError("nonnegative integer cube cutoff required")
    return n


def _high(k,n):
    return max(map(abs,k))>n


def _split(f,n):
    hi={key:v for key,v in f.items() if _high(key[0],n)}
    lo={key:v for key,v in f.items() if not _high(key[0],n)}
    return lo,hi


def _energy(f):
    return sum((ns._norm2(v) for v in f.values()),Fraction(0))


def shells(initial):
    """Exact disjoint dyadic shells 2^j <= |k|_infinity < 2^(j+1).

    Empty shells are omitted. Shell energies are normalized squared L2
    norms, and the critical mass uses the homogeneous X_-1 norm.
    """
    f=_mean_zero(local._initial(initial))
    groups={}
    for (k,j),v in f.items():
        level=max(map(abs,k)).bit_length()-1
        groups.setdefault(level,{})[k,j]=v
    return {"version":"ns-dyadic-shells/v1","initial":local._pack(f),
            "critical_total":pack(_homogeneous(f,-1)),"energy_total":pack(_energy(f)),
            "shells":[{"level":j,"critical_mass":pack(_homogeneous(g,-1)),
                       "velocity_mass":pack(_homogeneous(g,0)),
                       "dissipation_mass":pack(_homogeneous(g,1)),
                       "energy":pack(_energy(g))}
                      for j,g in sorted(groups.items())]}


def verify_shells(initial,c):
    try:
        return c==shells(initial)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tail(initial,cutoff):
    f=_mean_zero(local._initial(initial))
    n=_cutoff(cutoff)
    lo,hi=_split(f,n)
    return {"version":"ns-critical-tail/v1","initial":local._pack(f),"cutoff":n,
            "low_critical":pack(_homogeneous(lo,-1)),
            "high_critical":pack(_homogeneous(hi,-1)),
            "low_velocity":pack(_homogeneous(lo,0)),
            "high_velocity":pack(_homogeneous(hi,0)),
            "high_energy":pack(_energy(hi))}


def verify_tail(initial,cutoff,c):
    try:
        return c==tail(initial,cutoff)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def tail_cutoff(initial,tolerance):
    """Minimal cutoff for strict smallness of the instantaneous critical tail.

    Sort only the occupied frequencies, never materialize a Fourier cube.
    """
    f=_mean_zero(local._initial(initial))
    eps=rational(tolerance)
    if eps<=0:
        raise ValueError("positive tolerance required")
    mass={}
    for (k,j),v in f.items():
        n=max(map(abs,k))
        mass[n]=mass.get(n,0)+sum(abs(a)+abs(b) for a,b in v)/sum(map(abs,k))
    rest=sum(mass.values(),Fraction(0))
    n=0
    if rest>=eps:
        for n in sorted(mass):
            rest-=mass[n]
            if rest<eps:
                break
    return {"version":"ns-critical-tail-cutoff/v1","tolerance":pack(eps),
            "tail":tail(initial,n)}


def verify_tail_cutoff(initial,tolerance,c):
    try:
        return c==tail_cutoff(initial,tolerance)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _envelope(M,E,nu,n,eta,theta,T,orders):
    """Scalar implications of a uniform high-frequency critical bound."""
    delta=nu/3-3*(1+theta)*eta
    count=(2*n+1)**3-1
    low_squared=6*count*E
    forcing=3*(1+1/theta)*low_squared
    result={"cutoff":n,"tail_hypothesis":pack(eta),"split_parameter":pack(theta),
            "horizon":pack(T),"initial_critical":pack(M),
            "initial_l2_squared":pack(E),"low_mode_count":count,
            "low_velocity_squared_bound":pack(low_squared),
            "forcing_bound":pack(forcing),"dissipation_margin":pack(delta),
            "status":"conditional_bounds" if delta>0 else "inconclusive",
            "critical_supremum_bound":None,"integrated_X1_bound":None,
            "integrated_X0_squared_bound":None,"gronwall_exponents":[]}
    if delta>0:
        A=M+T*forcing
        J=A*A/delta
        result.update(critical_supremum_bound=pack(A),
                      integrated_X1_bound=pack(A/delta),
                      integrated_X0_squared_bound=pack(J),
                      gronwall_exponents=[{"order":m,"exponent":pack(
                          3*(3*2**(m+1))**2*J/(2*nu))}
                          for m in orders])
    return result


def conditional(initial,viscosity,cutoff,tail_bound,theta,horizon,orders=None):
    """IF the smooth solution has X_-1 high tail <= eta on [0,T),
    derive cutoff-independent a priori bounds. Never assert the premise.
    """
    f=_mean_zero(local._initial(initial))
    n=_cutoff(cutoff)
    nu,eta,theta,T=map(rational,(viscosity,tail_bound,theta,horizon))
    orders=[0,1,2] if orders is None else orders
    if nu<=0 or eta<0 or theta<=0 or T<0:
        raise ValueError("invalid conditional estimate parameters")
    if type(orders) is not list or any(type(m) is not int or m<0 for m in orders):
        raise ValueError("nonnegative integer orders required")
    return {"version":"ns-tail-conditional/v1","initial":local._pack(f),
            "viscosity":pack(nu),"orders":orders[:],
            "premise":"uniform_high_critical_tail_unverified",
            "bounds":_envelope(_homogeneous(f,-1),_energy(f),nu,n,eta,theta,T,orders)}


def verify_conditional(initial,viscosity,cutoff,tail_bound,theta,horizon,orders,c):
    try:
        return c==conditional(initial,viscosity,cutoff,tail_bound,theta,horizon,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def continuation_tail(initial,viscosity,order,steps,certificate,cutoff,theta,orders=None):
    """Replay high critical tail bounds on the successful continuation prefix.

    Do not extrapolate a finite chain past its certified endpoint.
    """
    f=_mean_zero(local._initial(initial))
    n=_cutoff(cutoff)
    theta=rational(theta)
    if theta<=0 or not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("positive split parameter and valid chain required")
    eta=_homogeneous(_split(f,n)[1],-1)
    records=[]
    for record,step in zip(certificate["steps"],steps):
        c=record["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(record["end"])-unpack(record["start"])
        high=_split(local._read(step["approximation"]),n)[1]
        polynomial=_homogeneous(high,-1,T)
        error=unpack(c["outgoing_error"])/((n+1)*(n+2)**order)
        bound=polynomial+error
        eta=max(eta,bound)
        records.append({"index":record["index"],"polynomial_tail_bound":pack(polynomial),
                        "uncertainty_tail_bound":pack(error),"tail_bound":pack(bound)})
    T=unpack(certificate["covered_until"])
    d=conditional(initial,viscosity,n,eta,theta,T,orders)
    # The conditional theorem concerns a smooth solution. The arithmetic
    # verifies a tail bound for the certified mild path, not smoothness.
    return {"version":"ns-tail-continuation/v1","chain":certificate,
            "slabs":records,"covered_until":pack(T),"uniform_tail_bound":pack(eta),
            "conditional_estimate":d,"scope":"certified_mild_prefix_only"}


def verify_continuation_tail(initial,viscosity,order,steps,certificate,cutoff,theta,orders,c):
    try:
        return c==continuation_tail(initial,viscosity,order,steps,certificate,cutoff,theta,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
