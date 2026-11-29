"""Exact periodic nonlinear interaction geometry and invariant subspaces.

Heat-orbit tests group interactions by their exponential decay rates,
not only by their initial cancellation. Finite invariant subspaces
are checked for all real coefficient vectors, not sampled trajectories.
"""
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_vorticity as vort
from mathos.research import navier_stokes_anisotropic as anis


def _cross(v,w):
    return tuple(ns._add(ns._mul(v[(i+1)%3],w[(i+2)%3]),
                         ns._neg(ns._mul(v[(i+2)%3],w[(i+1)%3])))
                 for i in range(3))


def _sum_fields(*fields):
    out={}
    for f in fields:
        for key,v in f.items():
            local._accumulate(out,key,v)
    return out


def _scale_field(f,a):
    return {key:ns._vscale(v,a) for key,v in f.items() if a}


def _polarized(f,g):
    return _sum_fields(local._bilinear(f,g),local._bilinear(g,f))


def interactions(initial):
    """Unordered mode pairs and the projected rotational identity."""
    f=local._initial(initial)
    omega=vort._curl(f)
    pairs=[]
    direct={}
    rotational={}
    for ((p,j),v),((q,h),w) in combinations_with_replacement(sorted(f.items()),2):
        k=tuple(x+y for x,y in zip(p,q))
        a=tuple(ns._mul(ns._i(ns._dot(q,v)),z) for z in w)
        b=_cross(v,omega.get((q,h),ns._V))
        if p!=q:
            a=ns._vadd(a,tuple(ns._mul(ns._i(ns._dot(p,w)),z) for z in v))
            b=ns._vadd(b,_cross(w,omega.get((p,j),ns._V)))
        a=ns._project(k,a)
        b=ns._vscale(ns._project(k,b),-1)
        if a!=b:
            raise ArithmeticError("projected rotational pair identity failed")
        local._accumulate(direct,(k,0),a)
        local._accumulate(rotational,(k,0),b)
        pairs.append({"first":list(p),"second":list(q),"output":list(k),
                      "projected":local._pack({(k,0):a}) if a!=ns._V else [],
                      "squared_amplitude":pack(ns._norm2(a)),
                      "status":"cancelled" if a==ns._V else "active"})
    if direct!=rotational or direct!=local._bilinear(f,f):
        raise ArithmeticError("pair reconstruction failed")
    return {"version":"ns-interaction-geometry/v1","initial":local._pack(f),
            "pairs":pairs,"nonlinearity":local._pack(direct),
            "cancelled_pairs":sum(p["status"]=="cancelled" for p in pairs),
            "scope":"instantaneous_not_invariance"}


def verify_interactions(initial,c):
    try:
        return c==interactions(initial)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def helicity(initial,bits=64):
    """Exact curl energy/helicity and helical energy intervals.

    Curl eigenvalues are +/-sqrt(|k|^2). For nonsquare lengths
    report rational enclosures, not rounded eigenvectors.
    """
    if type(bits) is not int or bits<1:
        raise ValueError("positive precision required")
    f=local._initial(initial)
    omega=vort._curl(f)
    records=[]
    E=H=Q(0)
    for (k,j),v in sorted(f.items()):
        d=ns._norm(k)
        e=ns._norm2(v)
        z=omega.get((k,j),ns._V)
        h=ns._inner(v,z)
        E+=e
        H+=h
        if not d:
            records.append({"k":list(k),"energy_squared":pack(e),"helicity":pack(h),
                            "polarization":"mean"})
            continue
        if ns._norm2(z)!=d*e or h*h>d*e*e:
            raise ArithmeticError("curl spectral identity failed")
        lo,hi=anis._root(Q(h*h,d),bits)
        lo,hi=(lo,hi) if h>=0 else (-hi,-lo)
        plus=(max(Q(0),(e+lo)/2),min(e,(e+hi)/2))
        minus=(max(Q(0),(e-hi)/2),min(e,(e-lo)/2))
        length=isqrt(d)
        eigen=None
        if length*length==d:
            vp=ns._vscale(ns._vadd(v,ns._vscale(z,Q(1,length))),Q(1,2))
            vm=ns._vscale(ns._vadd(v,ns._vscale(z,-Q(1,length))),Q(1,2))
            if (ns._inner(vp,vm)!=0 or ns._vadd(vp,vm)!=v
                    or ns._norm2(vp)+ns._norm2(vm)!=e):
                raise ArithmeticError("helical splitting failed")
            eigen={"positive":local._pack({(k,0):vp}) if vp!=ns._V else [],
                   "negative":local._pack({(k,0):vm}) if vm!=ns._V else []}
        records.append({"k":list(k),"frequency_squared":d,"energy_squared":pack(e),
                        "helicity":pack(h),"positive_energy":anis._bounds(plus),
                        "negative_energy":anis._bounds(minus),"exact_split":eigen,
                        "polarization":("positive" if h>0 else "negative")
                        if h*h==d*e*e else "mixed"})
    return {"version":"ns-helical-energy/v1","initial":local._pack(f),"bits":bits,
            "energy_squared":pack(E),"helicity":pack(H),"modes":records}


def verify_helicity(initial,bits,c):
    try:
        return c==helicity(initial,bits)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def heat_orbit(initial,viscosity):
    """Decide exact heat evolution within the full nonlinear periodic PDE.

    Group every pair of input shells by sum of squared frequencies.
    Exponentials with distinct rates are linearly independent.
    """
    nu=rational(viscosity)
    if nu<=0:
        raise ValueError("positive viscosity required")
    f=local._initial(initial)
    shells={}
    for key,v in f.items():
        shells.setdefault(ns._norm(key[0]),{})[key]=v
    grouped={}
    for a,b in combinations_with_replacement(sorted(shells),2):
        term=local._bilinear(shells[a],shells[a]) if a==b else _polarized(shells[a],shells[b])
        g=grouped.setdefault(a+b,{})
        for key,v in term.items():
            local._accumulate(g,key,v)
    if _sum_fields(*grouped.values())!=local._bilinear(f,f):
        raise ArithmeticError("heat shell reconstruction failed")
    obstruction=next(({"rate_squared_sum":d,"nonlinearity":local._pack(g)}
                      for d,g in sorted(grouped.items()) if g),None)
    J=sum((sum(map(abs,k))*sum(abs(a)+abs(b) for a,b in v)/(nu*ns._norm(k))
           for (k,j),v in f.items() if ns._norm(k)),Q(0))
    return {"version":"ns-exact-heat-orbit/v1","initial":local._pack(f),"viscosity":pack(nu),
            "shells":[{"frequency_squared":d,"decay_rate":pack(nu*d),
                       "coefficients":local._pack(g)} for d,g in sorted(shells.items())],
            "interaction_groups":[{"rate_squared_sum":d,"nonlinearity":local._pack(g)}
                                  for d,g in sorted(grouped.items())],
            "obstruction":obstruction,"integrated_gradient_bound":pack(J) if obstruction is None else None,
            "status":"global_exact_heat" if obstruction is None else "heat_ansatz_refuted",
            "scope":"full_periodic_PDE_heat_ansatz_only"}


def verify_heat(initial,viscosity,c):
    try:
        return c==heat_orbit(initial,viscosity)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _flatten(f):
    return {(k,i,j):a for (k,h),v in f.items() for i,z in enumerate(v)
            for j,a in enumerate(z) if a}


def _subtract(f,g,a):
    for k,v in g.items():
        z=f.get(k,Q(0))-a*v
        if z:
            f[k]=z
        else:
            f.pop(k,None)


class _Span:
    """Sparse rational row elimination with exact original-basis coordinates."""
    def __init__(self,basis):
        self.n=len(basis)
        self.pivots=[]
        for i,f in enumerate(basis):
            rest,coeff=self.reduce(f)
            if not rest:
                raise ValueError("linearly independent real basis required")
            k=min(rest)
            a=rest[k]
            coords=[(Q(j==i)-x)/a for j,x in enumerate(coeff)]
            self.pivots.append((k,{key:v/a for key,v in rest.items()},coords))

    def reduce(self,f):
        rest=_flatten(f)
        coeff=[Q(0)]*self.n
        for k,row,coords in self.pivots:
            a=rest.get(k,Q(0))
            if a:
                _subtract(rest,row,a)
                coeff=[x+a*y for x,y in zip(coeff,coords)]
        return rest,coeff


def invariant_subspace(basis,initial,viscosity):
    """Check Laplacian and polarized projected advection closure.

    The basis consists of independent real solenoidal Fourier fields.
    Successful closure gives a finite polynomial ODE with global energy
    control; failed closure is a witness against this span, not a PDE
    singularity. Include the mean if needed.
    """
    nu=rational(viscosity)
    if nu<=0 or type(basis) is not list:
        raise ValueError("positive viscosity and basis list required")
    fields=[local._initial(x) for x in basis]
    u=local._initial(initial)
    span=_Span(fields)
    checks=[]
    def check(kind,indices,f):
        rem,coords=span.reduce(f)
        rebuilt=_sum_fields(*(_scale_field(g,a) for g,a in zip(fields,coords)))
        residual=_sum_fields(f,_scale_field(rebuilt,-1))
        if _flatten(residual)!=rem:
            raise ArithmeticError("span coordinate reconstruction failed")
        checks.append({"operation":kind,"indices":indices,
                       "coordinates":[pack(x) for x in coords],
                       "outside_span":local._pack(residual)})
    check("initial",[],u)
    for i,f in enumerate(fields):
        check("diffusion",[i],{key:ns._vscale(v,-nu*ns._norm(key[0]))
                               for key,v in f.items() if ns._norm(key[0])})
    for i,j in combinations_with_replacement(range(len(fields)),2):
        f,g=fields[i],fields[j]
        check("quadratic",[i,j],_scale_field(local._bilinear(f,f) if i==j else _polarized(f,g),-1))
    gram=[[pack(sum((ns._inner(v,g.get(key,ns._V)) for key,v in f.items()),Q(0)))
           for g in fields] for f in fields]
    failures=[i for i,c in enumerate(checks) if c["outside_span"]]
    return {"version":"ns-invariant-spectral-subspace/v1","initial":local._pack(u),
            "basis":[local._pack(f) for f in fields],"viscosity":pack(nu),
            "dimension":len(fields),"energy_gram":gram,"checks":checks,
            "failed_checks":failures,
            "status":"global_invariant_ODE" if not failures else "span_obstructed",
            "scope":"exact_closure_and_documented_finite_ODE_energy_argument"}


def verify_subspace(basis,initial,viscosity,c):
    try:
        return c==invariant_subspace(basis,initial,viscosity)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def discover_shell_span(initial,viscosity):
    """Automatic finite span proposal: the nonempty initial Laplacian shells."""
    from mathos.research import navier_stokes_continuation as cont
    f=local._initial(initial)
    shells={}
    for key,v in f.items():
        shells.setdefault(ns._norm(key[0]),{})[key]=v
    basis=[cont._rows(g) for d,g in sorted(shells.items())]
    return invariant_subspace(basis,initial,viscosity)


def verify_shell_span(initial,viscosity,c):
    try:
        return c==discover_shell_span(initial,viscosity)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _unpack_field(rows):
    return [{"k":r["k"],"j":r["j"],"u":[[str(unpack(x)) for x in a] for a in r["u"]]}
            for r in rows]


def closure_search(initial,viscosity):
    """Lazy closure discovery starting from the initial Laplacian shells.

    Every added vector is a verified independent residual, so the span
    strictly increases. A finite invariant span is a stopping condition,
    not a fixed dimension ceiling. Infinite closure may never terminate.
    """
    from mathos.research import navier_stokes_continuation as cont
    f=local._initial(initial)
    shells={}
    for key,v in f.items():
        shells.setdefault(ns._norm(key[0]),{})[key]=v
    basis=[cont._rows(g) for d,g in sorted(shells.items())]
    while True:
        c=invariant_subspace(basis,initial,viscosity)
        # Return independent copies: a consumer may edit yielded objects.
        yield c
        if not c["failed_checks"]:
            return
        # Recompute after yielding, so consumer mutation cannot alter search.
        c=invariant_subspace(basis,initial,viscosity)
        failure=c["checks"][c["failed_checks"][0]]
        basis.append(_unpack_field(failure["outside_span"]))


def assess_strategy(initial,viscosity,order,steps,*,horizon=None,base_step=1,bits=64):
    """Opt-in exact heat/finite-span route before directional fallback."""
    base=anis.assess_strategy(initial,viscosity,order,steps,horizon=horizon,
                              base_step=base_step,bits=bits)
    status=base["status"]
    heat=span=None
    if status=="prefix_only":
        heat=heat_orbit(initial,viscosity)
        if heat["status"]=="global_exact_heat":
            status="global_exact_heat"
        else:
            span=discover_shell_span(initial,viscosity)
            if span["status"]=="global_invariant_ODE":
                status="global_invariant_ODE"
    return {"version":"ns-interaction-strategy/v1","base":base,"heat":heat,
            "span":span,"status":status,
            "unresolved":base["unresolved"] if status=="prefix_only" else []}


def verify_strategy(initial,viscosity,order,steps,c,*,horizon=None,base_step=1,bits=64):
    try:
        return c==assess_strategy(initial,viscosity,order,steps,horizon=horizon,
                                  base_step=base_step,bits=bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
