"""Global perturbation criteria around certified periodic heat solutions.

The reference must pass the complete decay-rate cancellation test.
The critical barrier is a sufficient condition, not a necessary one.
All growth comparisons use rational arithmetic and symbolic powers.
"""
from fractions import Fraction as Q
from itertools import count
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_anisotropic as anis
from mathos.research import navier_stokes_interactions as geometry
from mathos.research import navier_stokes_vorticity as vort
from mathos.research import navier_stokes_weak_compactness as weak
from mathos.research import navier_stokes_critical as critical


def _strict_dyadic(M,n,R):
    """Decide M*2**n < R without allocating an enormous power.

    Shift only when the bit lengths show that the comparison is close;
    in that case n is bounded by the size of already represented integers.
    """
    if M==0:
        return True
    a,b=M.numerator*R.denominator,R.numerator*M.denominator
    l=a.bit_length()+n
    r=b.bit_length()
    if l!=r:
        return l<r
    return (a<<n)<b


def _shell_integral(v,nu,bits):
    # Integral_0^infinity Y_0(reference(t))^2. Every shell
    # sum of complex Euclidean lengths is bounded outward.
    shells={}
    for (k,j),u in v.items():
        d=ns._norm(k)
        hi=anis._root(Q(ns._norm2(u)),bits)[1]
        shells[d]=shells.get(d,Q(0))+hi
    J=sum((a*b/(nu*(d+e)) for d,a in shells.items()
           for e,b in shells.items()),Q(0))
    return shells,J


def certify(initial,reference,viscosity,radius=None,bits=64,orders=None):
    """Critical perturbation barrier around an independently replayed heat orbit."""
    u,nu,orders=anis._inputs(initial,viscosity,bits,orders)
    v=critical._mean_zero(local._initial(reference))
    R=nu/2 if radius is None else rational(radius)
    if not 0<R<nu:
        raise ValueError("require a strict radius between zero and viscosity")
    heat=geometry.heat_orbit(reference,nu)
    d=weak._difference(u,v)
    interval=anis._interval(d,None,Q(1),-1,bits)
    M=interval[1]
    squared_distance=sum((ns._norm2(x) for x in d.values()),Q(0))
    result={"version":"ns-heat-perturbation/v1","initial":local._pack(u),
            "reference":local._pack(v),"viscosity":pack(nu),"radius":pack(R),
            "bits":bits,"orders":orders[:],"reference_heat":heat,
            "difference":local._pack(d),"initial_critical_distance":anis._bounds(interval),
            "initial_l2_distance_squared":pack(squared_distance),
            "status":"reference_heat_refuted","envelope":None}
    if heat["status"]!="global_exact_heat":
        return result
    delta=nu-R
    shells,J=_shell_integral(v,nu,bits)
    A=2*J/delta
    exponent=(2*A).__ceil__()
    success=_strict_dyadic(M,exponent,R)
    # For success, a(t)<R and a'+(delta/2)b <= (2/delta)V_0(t)^2 a.
    # Integrate; use a<=R without materializing the growth envelope.
    B=2*(M+R*A)/delta if success else None
    if M==0:
        B=Q(0)
    Z=R*B if success else None
    total=2*(J+Z) if success else None
    higher=[]
    if success:
        for s in orders:
            C=2**(s+1)
            G=C*C*total/(2*nu)
            higher.append({"order":s,"initial_norm":anis._bounds(anis._interval(u,None,Q(1),s,bits)),
                           "gronwall_exponent":pack(G),"dyadic_growth_exponent":(2*G).__ceil__()})
    result["envelope"]={"reference_shell_masses":[{"frequency_squared":d,"upper":pack(a)}
                                                for d,a in sorted(shells.items())],
                        "reference_integrated_Y0_squared":pack(J),"margin":pack(delta),
                        "gronwall_exponent":pack(A),"dyadic_exponent":exponent,
                        "strict_barrier":success,
                        "perturbation_integrated_Y1_bound":pack(B) if success else None,
                        "perturbation_integrated_Y0_squared_bound":pack(Z) if success else None,
                        "total_integrated_Y0_squared_bound":pack(total) if success else None,
                        "higher_order_bounds":higher}
    result["status"]="global_perturbation_criterion" if success else "inconclusive"
    return result


def verify(initial,reference,viscosity,radius,bits,orders,c):
    try:
        return c==certify(initial,reference,viscosity,radius,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _proposals(u):
    """Finite exact reference candidates, deduplicated in canonical order."""
    shells={}
    for key,a in u.items():
        shells.setdefault(ns._norm(key[0]),{})[key]=a
    omega=vort._curl(u)
    candidates=[("full_initial",u)]
    for d,f in sorted(shells.items()):
        candidates.append(("laplacian_shell",f))
        r=isqrt(d)
        if r*r==d:
            for sign in (1,-1):
                h={}
                for key,a in f.items():
                    b=ns._vscale(ns._vadd(a,ns._vscale(omega.get(key,ns._V),Q(sign,r))),Q(1,2))
                    if b!=ns._V:
                        h[key]=b
                candidates.append(("positive_helical_shell" if sign==1 else "negative_helical_shell",h))
    candidates.append(("zero",{}))
    seen=set()
    for method,f in candidates:
        key=tuple(sorted(f.items()))
        if key not in seen:
            seen.add(key)
            yield method,f


def discover(initial,viscosity,radius=None,bits=64,orders=None):
    """Try exact shell and helical orthogonal projections as heat references.

    Each tested reference is replayed. Finite candidate selection does not
    claim completeness over all heat orbits or all perturbation metrics.
    """
    u,nu,orders=anis._inputs(initial,viscosity,bits,orders)
    attempts=[]
    selected=None
    for method,f in _proposals(u):
        ref=cont._rows(f)
        c=certify(initial,ref,nu,radius,bits,orders)
        attempts.append({"method":method,"certificate":c})
        if c["status"]=="global_perturbation_criterion":
            selected=len(attempts)-1
            break
    return {"version":"ns-heat-reference-discovery/v1","attempts":attempts,
            "selected":selected,"status":"sufficient_criterion_found" if selected is not None else "unresolved",
            "scope":"initial_shell_and_rational_helical_proposals_only"}


def verify_discovery(initial,viscosity,radius,bits,orders,c):
    try:
        return c==discover(initial,viscosity,radius,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def refine(initial,viscosity,bits=16,orders=None):
    """Dovetail dyadic radii with increasing radical precision.

    Every interior dyadic radius and arbitrarily high precision for it
    is eventually checked. A strict witness may terminate the stream;
    a failed attempt does not establish any obstruction.
    """
    _,nu,_=anis._inputs(initial,viscosity,bits,orders)
    for stage in count(1):
        # Enumerate (radius denominator exponent, precision exponent)
        # on successive diagonals. Odd numerators avoid duplicates.
        for level in range(1,stage+1):
            precision=bits*2**(stage-level)
            for numerator in range(1,2**level,2):
                R=nu*Q(numerator,2**level)
                c=discover(initial,nu,R,precision,orders)
                yield c
                if c["status"]=="sufficient_criterion_found":
                    return


def assess_strategy(initial,viscosity,order,steps,*,horizon=None,base_step=1,bits=64):
    """Preserve old replay versions via an opt-in perturbation wrapper."""
    base=geometry.assess_strategy(initial,viscosity,order,steps,horizon=horizon,
                                  base_step=base_step,bits=bits)
    status=base["status"]
    result=None
    if status=="prefix_only" and (ns._K0,0) not in local._initial(initial):
        result=discover(initial,viscosity,bits=bits,orders=[0,order])
        if result["status"]=="sufficient_criterion_found":
            status="global_near_invariant"
    return {"version":"ns-near-invariant-strategy/v1","base":base,"perturbation":result,
            "status":status,"unresolved":base["unresolved"] if status=="prefix_only" else []}


def verify_strategy(initial,viscosity,order,steps,c,*,horizon=None,base_step=1,bits=64):
    try:
        return c==assess_strategy(initial,viscosity,order,steps,horizon=horizon,
                                  base_step=base_step,bits=bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
