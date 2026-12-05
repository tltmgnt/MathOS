"""Relative energy witnesses for periodic incompressible Navier-Stokes.

All arithmetic is exact. Weak-strong implications use the documented
relative energy argument and apply only to energy-admissible weak
solutions, not arbitrary distributional solutions.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_critical as critical
from mathos.research import navier_stokes_weak_compactness as w


def _endpoint_norm(f,t):
    a={}
    for (k,j),z in f.items():
        local._accumulate(a,(k,0),ns._vscale(z,t**j))
    return sum((ns._norm2(z) for z in a.values()),Q(0))


def _gradient_integral(f,T):
    # Integral of a Fourier absolute majorant for the operator norm
    # of the velocity gradient, not a sampled gradient estimate.
    return sum((sum(map(abs,k))*sum(abs(a)+abs(b) for a,b in v)*
                T**(j+1)/(j+1) for (k,j),v in f.items()),Q(0))


def _envelope(initial_squared,gradient_integral,residual_squared,horizon,weight):
    """Symbolic upper bound B exp(A) <= B*2^ceil(2*A).

    Bounds the squared distance plus 2 nu times accumulated gradient
    error under the relative energy inequality. Residual work is
    absorbed using 2 <r,d> <= weight*||d||^2 + ||r||^2/weight.
    If the residual vanishes, omit both extra terms.
    """
    A=2*gradient_integral
    B=initial_squared
    if residual_squared:
        A+=weight*horizon
        B+=residual_squared/weight
    return {"initial_distance_squared":pack(initial_squared),
            "integrated_gradient_majorant":pack(gradient_integral),
            "integrated_residual_difference_squared":pack(residual_squared),
            "young_weight":pack(weight),"prefactor":pack(B),
            "gronwall_exponent":pack(A),"dyadic_exponent":(2*A).__ceil__(),
            "bound_form":"prefactor_times_two_to_dyadic_exponent",
            "zero_error":B==0}


def polynomial_pair(first,second,viscosity,horizon,young_weight=1):
    """Check the full relative energy identity for two Fourier polynomials."""
    nu,T,lam=map(rational,(viscosity,horizon,young_weight))
    if min(nu,T,lam)<=0:
        raise ValueError("positive viscosity, horizon and Young weight required")
    u,v=local._read(first),local._read(second)
    d=w._difference(u,v)
    r=w._difference(local._residual(u,nu),local._residual(v,nu))
    initial,final=_endpoint_norm(d,Q(0)),_endpoint_norm(d,T)
    diss=nu*w._pair(d,d,T,gradient=True)
    transport=w._pair(local._bilinear(u,d),d,T)
    stretching=w._pair(local._bilinear(d,v),d,T)
    work=w._pair(r,d,T)
    if transport!=0 or (final-initial)/2+diss!=work-stretching:
        raise ArithmeticError("relative energy identity failed")
    J=_gradient_integral(v,T)
    R=w._pair(r,r,T)
    return {"version":"ns-relative-polynomial-pair/v1",
            "first":local._pack(u),"second":local._pack(v),
            "viscosity":pack(nu),"horizon":pack(T),
            "initial_distance_squared":pack(initial),"final_distance_squared":pack(final),
            "integrated_viscous_distance":pack(diss),
            "transport_pairing":pack(transport),"stretching_pairing":pack(stretching),
            "residual_work":pack(work),
            "envelope":_envelope(initial,J,R,T,lam),
            "scope":"exact_polynomial_relative_energy_not_weak_solution"}


def verify_pair(first,second,viscosity,horizon,young_weight,c):
    try:
        return c==polynomial_pair(first,second,viscosity,horizon,young_weight)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def residual_stability(initial,reference,viscosity,horizon,young_weight=1):
    """Compare any Leray-Hopf solution with a smooth polynomial reference.

    Initial data are exact. The reference need not solve the PDE.
    The residual is checked on the entire Fourier support.
    """
    nu,T,lam=map(rational,(viscosity,horizon,young_weight))
    if min(nu,T,lam)<=0:
        raise ValueError("positive viscosity, horizon and Young weight required")
    u,v=local._initial(initial),local._read(reference)
    d=w._difference(u,{key:a for key,a in v.items() if key[1]==0})
    M=_endpoint_norm(d,Q(0))
    r=local._residual(v,nu)
    R=w._pair(r,r,T)
    J=_gradient_integral(v,T)
    return {"version":"ns-relative-residual-stability/v1",
            "initial":local._pack(u),"reference":local._pack(v),
            "viscosity":pack(nu),"horizon":pack(T),
            "reference_residual":local._pack(r),
            "envelope":_envelope(M,J,R,T,lam),
            "scope":"conditional_Leray_Hopf_comparison_on_interval"}


def verify_residual_stability(initial,reference,viscosity,horizon,young_weight,c):
    try:
        return c==residual_stability(initial,reference,viscosity,horizon,young_weight)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def continuation_stability(initial,competitor_initial,viscosity,order,steps,certificate):
    """Compare energy-admissible weak solutions with the replayed mild path.

    An order >=1 path supplies a spatial Lipschitz majorant.
    Failed slabs do not extend the uniqueness or stability interval.
    """
    if type(order) is not int or order<1:
        raise ValueError("at least one Wiener derivative required")
    if not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("valid continuation chain required")
    a,b=local._initial(initial),local._initial(competitor_initial)
    M=_endpoint_norm(w._difference(a,b),Q(0))
    J=Q(0)
    records=[]
    for record,step in zip(certificate["steps"],steps):
        c=record["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(record["end"])-unpack(record["start"])
        e=unpack(c["outgoing_error"])
        # Use the nominal gradient integral plus uniform error.
        L=_gradient_integral(local._read(step["approximation"]),T)+T*e
        U=T*unpack(c["uniform_norm_bound"])
        L=min(L,U)
        J+=L
        records.append({"index":record["index"],"gradient_integral_bound":pack(L),
                        "cumulative_gradient_integral_bound":pack(J)})
    T=unpack(certificate["covered_until"])
    return {"version":"ns-relative-continuation/v1","chain":certificate,
            "competitor_initial":local._pack(b),"covered_until":pack(T),
            "slabs":records,"envelope":_envelope(M,J,Q(0),T,Q(1)),
            "status":"same_data_uniqueness_on_prefix" if not M else "stability_on_prefix",
            "scope":"conditional_on_energy_admissible_weak_competitor"}


def verify_continuation(initial,competitor_initial,viscosity,order,steps,certificate,c):
    try:
        return c==continuation_stability(initial,competitor_initial,viscosity,order,steps,certificate)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def global_stability(initial,competitor_initial,viscosity,certificate):
    """Global weak-strong stability under the replayed critical smallness test.

    The comparator has finite Fourier initial data and the documented
    global smooth solution from the critical-space engine.
    """
    if not critical.verify(initial,viscosity,certificate.get("orders"),certificate):
        raise ValueError("invalid critical-space certificate")
    a,b=local._initial(initial),local._initial(competitor_initial)
    M=_endpoint_norm(w._difference(a,b),Q(0))
    c=certificate["criterion"]
    success=c["status"]=="critical_small_data"
    J=unpack(c["integrated_X1_bound"]) if success else None
    return {"version":"ns-relative-global-critical/v1","critical":certificate,
            "competitor_initial":local._pack(b),
            "envelope":_envelope(M,J,Q(0),Q(0),Q(1)) if success else None,
            "status":("same_data_global_uniqueness" if not M else "global_stability")
                     if success else "inconclusive",
            "scope":"conditional_on_energy_admissible_weak_competitor_and_documented_critical_argument"}


def verify_global(initial,competitor_initial,viscosity,certificate,c):
    try:
        return c==global_stability(initial,competitor_initial,viscosity,certificate)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError):
        return False
