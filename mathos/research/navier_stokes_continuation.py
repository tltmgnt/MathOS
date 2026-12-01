"""Replayable local continuation and global small-data criteria for periodic NS.

The mathematical conclusions use weighted Wiener-space semigroup bounds.
Arithmetic replay is separate from the scoped Lean contracts.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_engine as ns


def _rows(f):
    return [{"k":list(k),"j":j,"u":[[str(a),str(b)] for a,b in v]}
            for (k,j),v in sorted(f.items())]


def _endpoint(rows,T):
    f={}
    for (k,j),v in local._read(rows).items():
        local._accumulate(f,(k,0),ns._vscale(v,T**j))
    return f


def _slab(center,incoming,approximation,nu,T,R,H,s):
    """Robust certificate for every initial state within the incoming ball."""
    incoming=rational(incoming)
    if incoming<0:
        raise ValueError("nonnegative incoming uncertainty required")
    c=local.certify(center,approximation,nu,T,R,H,s)
    T,R,H=map(rational,(T,R,H))
    D=unpack(c["defect"])+incoming
    V=unpack(c["approximation_bound"])
    q=unpack(c["contraction_factor"])
    image=D+H*(2*V+R)*R
    ok=image<=R and q<1
    end=_endpoint(approximation,T)
    # The fixed-point distance bound holds uniformly throughout the slab.
    error=min(R,D/(1-q)) if ok else None
    return {"version":"ns-robust-slab/v1","nominal":c,"incoming_error":pack(incoming),
            "robust_defect":pack(D),"robust_image":pack(image),
            "endpoint":local._pack(end),"outgoing_error":pack(error) if ok else None,
            "uniform_norm_bound":pack(V+error) if ok else None,
            "status":"certified_slab" if ok else "inconclusive"}


def slab(center,incoming,approximation,viscosity,horizon,radius,smoothing,order):
    return _slab(center,incoming,approximation,viscosity,horizon,radius,smoothing,order)


def verify_slab(center,incoming,approximation,viscosity,horizon,radius,smoothing,order,c):
    try:
        return c==slab(center,incoming,approximation,viscosity,horizon,radius,smoothing,order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def adaptive_slab(center,incoming,viscosity,order,degree,horizon,radius,smoothing):
    """Try quarter-length slabs and half-sized smoothing bounds lazily.

    Each attempt is a proposal for chain(); no standalone unknown
    initial state is asserted to come from a preceding trajectory.
    """
    incoming,T,R,H=map(rational,(incoming,horizon,radius,smoothing))
    if incoming<0 or incoming>=R:
        raise ValueError("adaptive radius must exceed incoming uncertainty")
    v=local.taylor(center,viscosity,degree)
    while True:
        step={"approximation":v,"horizon":str(T),"radius":str(R),"smoothing":str(H)}
        c=slab(center,incoming,v,viscosity,T,R,H,order)
        yield {"step":step,"certificate":c}
        if c["status"]=="certified_slab":
            return
        T/=4
        H/=2


def chain(initial,viscosity,order,steps):
    """Replay a finite contiguous chain starting at exact initial data.

    Each next center is the preceding polynomial endpoint; its incoming
    uncertainty is the preceding checked error, never reset to zero.
    Stop at the first failed sufficient condition.
    """
    nu=rational(viscosity)
    if nu<=0 or type(order) is not int or order<0 or type(steps) is not list:
        raise ValueError("positive viscosity, natural order and step list required")
    f=local._initial(initial)
    t,error,peak=Fraction(0),Fraction(0),local._bound(f,1,order)
    center=_rows(f)
    records=[]
    for i,step in enumerate(steps):
        if type(step) is not dict or set(step)!={"approximation","horizon","radius","smoothing"}:
            raise ValueError("invalid slab specification")
        v=step["approximation"]
        T=rational(step["horizon"])
        c=slab(center,error,v,nu,T,step["radius"],step["smoothing"],order)
        ok=c["status"]=="certified_slab"
        records.append({"index":i,"start":pack(t),"end":pack(t+T),
                        "certificate":c})
        if not ok:
            break
        t+=T
        error=unpack(c["outgoing_error"])
        f=_endpoint(v,T)
        center=_rows(f)
        peak=max(peak,unpack(c["uniform_norm_bound"]))
    complete=len(records)==len(steps) and all(
        x["certificate"]["status"]=="certified_slab" for x in records)
    return {"version":"ns-continuation/v1","initial":local._pack(local._initial(initial)),
            "viscosity":pack(nu),"order":order,"steps":records,"covered_until":pack(t),
            "endpoint":local._pack(f),"endpoint_error":pack(error),
            "uniform_norm_bound":pack(peak),
            "status":"covered" if complete else "inconclusive"}


def verify_chain(initial,viscosity,order,steps,c):
    try:
        return c==chain(initial,viscosity,order,steps)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _global_bound(M,nu,B,s):
    """Infinite-horizon exponentially weighted fixed-point inequalities."""
    if B<=0:
        raise ValueError("positive global radius required")
    K=18/nu
    image=M+K*B*B
    q=2*K*B
    return {"version":"ns-small-data-bound/v1","initial_norm_bound":pack(M),
            "viscosity":pack(nu),"order":s,"radius":pack(B),
            "integrated_smoothing_bound":pack(K),"image_bound":pack(image),
            "contraction_factor":pack(q),"decay_rate":pack(nu/2),
            "status":"global_mild_solution" if image<=B and q<1 else "inconclusive"}


def small_data(initial,viscosity,order,radius):
    """Global mean-zero mild solution, with exponential Wiener norm decay."""
    nu,B=map(rational,(viscosity,radius))
    if nu<=0 or type(order) is not int or order<0:
        raise ValueError("positive viscosity and natural order required")
    f=local._initial(initial)
    if (ns._K0,0) in f:
        raise ValueError("mean-zero initial data required")
    return {"version":"ns-global-small-data/v1","initial":local._pack(f),
            "bound":_global_bound(local._bound(f,1,order),nu,B,order)}


def verify_small_data(initial,viscosity,order,radius,c):
    try:
        return c==small_data(initial,viscosity,order,radius)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def continuation_audit(initial, viscosity, order, radius, data_scope):
    """Audit the zero-centered Wiener contraction route at time zero.

    For arbitrary data the supplied initial field is a replayable example,
    never evidence for a uniform initial norm bound.
    """
    if data_scope not in ("supplied_initial", "arbitrary_mean_zero"):
        raise ValueError("unknown initial-data scope")
    sample = small_data(initial, viscosity, order, radius)
    bound = sample["bound"]
    radius_value = unpack(bound["radius"])
    invariant = unpack(bound["image_bound"]) <= radius_value
    contracts = unpack(bound["contraction_factor"]) < 1
    has_norm = data_scope == "supplied_initial"
    steps = []

    def record(name, requires, statement, justified):
        steps.append({"id": name, "requires": requires, "statement": statement,
                      "status": "discharged" if justified else "open"})

    record("initial_norm", [], "The initial Wiener norm is at most M.", has_norm)
    record("invariant_ball", ["initial_norm"], "M + K B² ≤ B",
           has_norm and invariant)
    record("strict_contraction", [], "2 K B < 1", contracts)
    record("global_tail", ["invariant_ball", "strict_contraction"],
           "For every t ≥ 0 the mild solution satisfies ||u(t)||_s ≤ B exp(-νt/2).",
           has_norm and invariant and contracts)
    first_gap = next((s["id"] for s in steps if s["status"] == "open"), None)
    return {"version": "ns-continuation-audit/v1", "data_scope": data_scope,
            "setting": "unforced real solenoidal mean-zero fields on the periodic 3-torus",
            "target": steps[-1]["statement"], "horizon": "infinite",
            "cutoff_dependence": "K = 18/ν is independent of the Fourier cutoff",
            "analytic_dependencies": ["weighted Wiener semigroup estimate",
                                      "completeness", "Banach fixed-point theorem"],
            "sample": sample, "steps": steps, "first_gap": first_gap,
            "status": "unresolved" if first_gap else "global_mild_solution",
            "arbitrary_data_global_regularity": "open"}


def global_from_chain(initial,viscosity,order,steps,certificate,radius):
    """Attach an infinite tail only to a replayed successful finite chain."""
    if not verify_chain(initial,viscosity,order,steps,certificate) or certificate["status"]!="covered":
        raise ValueError("complete checked chain required")
    if (ns._K0,0) in local._initial(initial):
        raise ValueError("mean-zero initial data required")
    nu,B=map(rational,(viscosity,radius))
    f=_endpoint(steps[-1]["approximation"],rational(steps[-1]["horizon"])) if steps else local._initial(initial)
    M=local._bound(f,1,order)+unpack(certificate["endpoint_error"])
    return {"version":"ns-continuation-global/v1","chain":certificate,
            "tail":_global_bound(M,nu,B,order)}


def chain_tail_audit(initial, viscosity, order, steps, radius):
    """Locate the first failed sufficient condition on a supplied trajectory."""
    if rational(radius) <= 0:
        raise ValueError("positive tail radius required")
    prefix = chain(initial, viscosity, order, steps)
    report = {"version": "ns-chain-tail-audit/v1", "chain": prefix,
              "tail_start": None, "tail": None, "status": "unresolved",
              "first_gap": None, "arbitrary_data_global_regularity": "open"}
    if prefix["status"] != "covered":
        failed = prefix["steps"][-1]
        index = failed["index"]
        cert = failed["certificate"]
        condition = ("invariant_ball" if unpack(cert["robust_image"]) >
                     rational(steps[index]["radius"]) else "strict_contraction")
        report["first_gap"] = {"stage": "slab", "index": index, "condition": condition}
        return report
    if (ns._K0, 0) in local._initial(initial):
        report["first_gap"] = {"stage": "tail", "condition": "mean_zero"}
        return report
    tail = global_from_chain(initial, viscosity, order, steps, prefix, radius)["tail"]
    report["tail"] = tail
    if tail["status"] == "global_mild_solution":
        report.update(status=tail["status"], tail_start=prefix["covered_until"])
    else:
        condition = ("invariant_ball" if unpack(tail["image_bound"]) >
                     unpack(tail["radius"]) else "strict_contraction")
        report["first_gap"] = {"stage": "tail", "condition": condition}
    return report


def verify_global_from_chain(initial,viscosity,order,steps,certificate,radius,c):
    try:
        return c==global_from_chain(initial,viscosity,order,steps,certificate,radius)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def energy_bounds(initial,viscosity,order,radius,c):
    """Uniform energy and integrated dissipation on the certified global tail.

    Normalized spatial L2. These are upper bounds, not a computed energy
    equality or a general Leray-Hopf certificate.
    """
    if not verify_small_data(initial,viscosity,order,radius,c) or c["bound"]["status"]!="global_mild_solution":
        raise ValueError("successful global small-data certificate required")
    B,nu=map(rational,(radius,viscosity))
    return {"version":"ns-global-energy/v1","global":c,
            "kinetic_energy_bound":pack(B*B/2),
            "enstrophy_bound":pack(B*B/2) if order>=1 else None,
            "integrated_gradient_squared_bound":pack(B*B/nu) if order>=1 else None,
            "integrated_viscous_dissipation_bound":pack(B*B) if order>=1 else None,
            "laplacian_l2_squared_bound":pack(B*B) if order>=2 else None}


def verify_energy_bounds(initial,viscosity,order,radius,c,w):
    try:
        return w==energy_bounds(initial,viscosity,order,radius,c)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
