"""Exact anisotropic quadratic Fourier norms and critical regularity routes.

The norm is adapted only to a proved invariant frequency plane. Positive
normal weights preserve equivalence to the Euclidean coefficient norm.
Analytic smooth-limit arguments are documented, not kernel refinements.
"""
from fractions import Fraction as Q
from math import gcd,isqrt
from mathos.research.analytic_intervals import rational,pack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_critical as critical
from mathos.research.navier_stokes_partial_regularity import _root_upper


def _cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def _primitive(n):
    n=ns._mode(n)
    d=gcd(*n)
    if not d:
        raise ValueError("nonzero plane normal required")
    n=tuple(x//d for x in n)
    return n if next(x for x in n if x)>0 else tuple(-x for x in n)


def _support(f):
    """Exact rank and an integer normal for rank two."""
    modes=sorted(k for k,j in f)
    if not modes:
        return 0,None
    k=modes[0]
    n=next((c for q in modes if (c:=_cross(k,q))!=(0,0,0)),None)
    if n is None:
        return 1,None
    if any(_dot(n,q) for q in modes):
        return 3,None
    return 2,_primitive(n)


def _split_squared(v,n):
    total=ns._norm2(v)
    if n is None:
        return total,Q(0)
    a,b=ns._dot(n,v)
    normal=(a*a+b*b)/ns._norm(n)
    tangent=total-normal
    if min(tangent,normal)<0:
        raise ArithmeticError("orthogonal split failed")
    return tangent,normal


def _root(x,bits):
    """Exact rational roots when possible, otherwise outward dyadic interval."""
    if x<0:
        raise ValueError("nonnegative radicand required")
    a,b=isqrt(x.numerator),isqrt(x.denominator)
    if a*a==x.numerator and b*b==x.denominator:
        q=Q(a,b)
        return q,q
    hi=_root_upper(x,bits)
    return max(Q(0),hi-Q(1,1<<bits)),hi


def _interval(f,n,eta,order,bits,part="metric"):
    lo=hi=Q(0)
    for (k,j),v in f.items():
        a,b=_split_squared(v,n)
        x={"metric":a+eta*eta*b,"tangent":a,"normal":b}[part]
        l,h=_root(x*Q(ns._norm(k))**order,bits)
        lo+=l
        hi+=h
    return lo,hi


def _bounds(pair):
    return {"lower":pack(pair[0]),"upper":pack(pair[1])}


def _inputs(initial,viscosity,bits,orders):
    f=critical._mean_zero(local._initial(initial))
    nu=rational(viscosity)
    if nu<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive viscosity and precision required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer orders required")
    return f,nu,orders


def criterion(initial,viscosity,normal=None,weight=1,bits=64,orders=None):
    """Check a positive definite metric commuting with every plane projector."""
    f,nu,orders=_inputs(initial,viscosity,bits,orders)
    eta=rational(weight)
    n=None if normal is None else _primitive(normal)
    if not 0<eta<=1 or (n is None and eta!=1):
        raise ValueError("positive normal weight <=1; isotropic weight must be one")
    if n is not None and any(_dot(k,n) for k,j in f):
        raise ValueError("initial support not contained in the invariant plane")
    G=[[Q(i==j)+(eta*eta-1)*Q(n[i]*n[j],ns._norm(n))
        if n is not None else Q(i==j) for j in range(3)] for i in range(3)]
    bounds=_interval(f,n,eta,-1,bits)
    active=_interval(f,n,eta,-1,bits,"tangent")
    passive=_interval(f,n,eta,-1,bits,"normal")
    M=min(bounds[1],active[1]+eta*passive[1])
    delta=nu-M
    J=M*M/delta if delta>0 else None
    higher=[]
    if J is not None:
        for s in orders:
            C=2**(s+1)
            growth=C*C*J/(2*nu)
            higher.append({"order":s,"initial_norm":_bounds(_interval(f,n,eta,s,bits)),
                           "gronwall_exponent":pack(growth),
                           "dyadic_growth_exponent":(2*growth).__ceil__()})
    return {"version":"ns-anisotropic-critical/v1","initial":local._pack(f),
            "viscosity":pack(nu),"normal":None if n is None else list(n),
            "weight":pack(eta),"metric":[[pack(x) for x in row] for row in G],
            "eigenvalue_bounds":[pack(eta*eta),pack(Q(1))],
            "precision_bits":bits,"orders":orders[:],
            "critical_interval":_bounds((bounds[0],M)),
            "active_critical_interval":_bounds(active),
            "passive_critical_interval":_bounds(passive),
            "margin":pack(delta),"integrated_X1_bound":pack(M/delta) if J is not None else None,
            "integrated_X0_squared_bound":pack(J) if J is not None else None,
            "higher_order_bounds":higher,
            "status":"critical_small_data" if J is not None else "inconclusive",
            "dependencies":["invariant_plane_closed_under_convolution","positive_definite_metric",
                            "commuting_Leray_projection_contraction","dual_frequency_Cauchy_Schwarz",
                            "critical_Galerkin_barrier","documented_smooth_limit_not_kernel_refined"]}


def verify_criterion(initial,viscosity,normal,weight,bits,orders,c):
    try:
        return c==criterion(initial,viscosity,normal,weight,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def synthesize(initial,viscosity,bits=64,orders=None):
    """Select a norm from support geometry; never infer a singularity."""
    f,nu,orders=_inputs(initial,viscosity,bits,orders)
    rank,n=_support(f)
    if rank<=1:
        # All wavevectors are parallel; solenoidal advection is identically
        # zero, including future heat evolution on the same support.
        return {"version":"ns-directional-synthesis/v1","initial":local._pack(f),
                "viscosity":pack(nu),"rank":rank,"normal":None,"precision_bits":bits,
                "orders":orders[:],"criterion":None,
                "heat_modes":[{"k":list(k),"decay_rate":pack(nu*ns._norm(k))}
                              for k,j in sorted(f)],
                "status":"global_collinear_heat","unresolved":[]}
    A=_interval(f,n,Q(1),-1,bits,"tangent")
    B=_interval(f,n,Q(1),-1,bits,"normal")
    eta=Q(1)
    if n is not None and A[1]<nu and B[1]:
        eta=min(Q(1),(nu-A[1])/(2*B[1]))
    c=criterion(initial,nu,n,eta,bits,orders)
    success=c["status"]=="critical_small_data"
    obstruction=A[0]>=nu
    status=("sufficient_criterion_found" if success else
            "metric_template_obstructed" if obstruction else "refine_precision")
    return {"version":"ns-directional-synthesis/v1","initial":local._pack(f),
            "viscosity":pack(nu),"rank":rank,"normal":None if n is None else list(n),
            "precision_bits":bits,"orders":orders[:],"criterion":c,"heat_modes":[],
            "status":status,"unresolved":[] if success else
                ["different_regularity_argument" if obstruction else "sharpen_radical_enclosures"],
            "obstruction_scope":"plane_normal_weight_family_only" if obstruction else None}


def verify_synthesis(initial,viscosity,bits,orders,c):
    try:
        return c==synthesize(initial,viscosity,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def refine(initial,viscosity,bits=16,orders=None):
    """Lazy precision doubling; boundary cases may remain unresolved."""
    while True:
        c=synthesize(initial,viscosity,bits,orders)
        yield c
        if c["status"]!="refine_precision":
            return
        bits*=2


def assess_strategy(initial,viscosity,order,steps,*,horizon=None,base_step=1,bits=64):
    """Opt-in stronger route, preserving all legacy strategy certificate versions."""
    if type(bits) is not int or bits<1:
        raise ValueError("positive precision required")
    from mathos.research import navier_stokes_strategy as strategy
    base=strategy.assess(initial,viscosity,order,steps,horizon=horizon,base_step=base_step)
    result=base["status"]
    directional=None
    if result=="prefix_only" and (ns._K0,0) not in local._initial(initial):
        directional=synthesize(initial,viscosity,bits,[0,order])
        if directional["status"] in ("global_collinear_heat","sufficient_criterion_found"):
            result="global_directional"
    return {"version":"ns-directional-strategy/v1","base":base,
            "directional":directional,"bits":bits,"status":result,
            "unresolved":base["unresolved"] if result=="prefix_only" else []}


def verify_strategy(initial,viscosity,order,steps,c,*,horizon=None,base_step=1,bits=64):
    try:
        return c==assess_strategy(initial,viscosity,order,steps,horizon=horizon,
                                  base_step=base_step,bits=bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
