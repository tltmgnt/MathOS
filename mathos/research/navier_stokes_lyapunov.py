"""Quadratic Lyapunov synthesis on replayed finite invariant NS spans.

The finite-dimensional cubic cancellation is checked coefficient by
coefficient, for every real coordinate vector. Mean modes are separated
from the dissipative fluctuation. No time discretization is used.
"""
from fractions import Fraction as Q
from itertools import count
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_anisotropic as anis
from mathos.research import navier_stokes_interactions as geo
from mathos.research import navier_stokes_near_invariant as near
from mathos.research import navier_stokes_weak_compactness as weak
from mathos.research.finite_spectral_gap import _ldl
from mathos.research.rational_cohomology import matrix


def _mean(f):
    return f.get((ns._K0,0),ns._V)


def _fluctuation(f):
    return {key:v for key,v in f.items() if key[0]!=ns._K0}


def _gram(fields,s):
    return [[sum((Q(ns._norm(k))**s*ns._inner(v,g.get((k,j),ns._V))
                  for (k,j),v in f.items() if k!=ns._K0),Q(0))
             for g in fields] for f in fields]


def _pack_matrix(A):
    return [[pack(x) for x in row] for row in A]


def _psd(A):
    return _ldl(matrix(len(A),len(A),A))


def _quad(A,x):
    return sum((x[i]*A[i][j]*x[j] for i in range(len(x))
                for j in range(len(x))),Q(0))


def lyapunov(basis,reference,viscosity,order=0):
    """Test the fluctuation H^order quadratic Lyapunov function.

    The support is exactly the union of all basis supports. The cubic
    derivative must vanish identically, not merely at the initial state.
    """
    if type(order) is not int or order<0:
        raise ValueError("nonnegative integer metric order required")
    nu=rational(viscosity)
    closure=geo.invariant_subspace(basis,reference,nu)
    result={"version":"ns-invariant-lyapunov/v1","closure":closure,
            "order":order,"status":"span_obstructed","metric":None}
    if closure["status"]!="global_invariant_ODE":
        return result
    fields=[local._initial(f) for f in basis]
    n=len(fields)
    G=_gram(fields,order)
    D=_gram(fields,order+1)
    support=sorted({k for f in fields for k,j in f if k!=ns._K0})
    lam=min((ns._norm(k) for k in support),default=1)
    diff=[[D[i][j]-lam*G[i][j] for j in range(n)] for i in range(n)]
    psd=_psd(G)
    gap=_psd(diff)
    if psd is None or gap is None:
        raise ArithmeticError("weighted Gram positivity failed")
    cubic={}
    linear=[[Q(0) for j in range(n)] for i in range(n)]
    x=None
    for c in closure["checks"]:
        a=list(map(unpack,c["coordinates"]))
        if c["operation"]=="initial":
            x=a
        elif c["operation"]=="diffusion":
            j=c["indices"][0]
            for i in range(n):
                linear[i][j]=a[i]
        elif c["operation"]=="quadratic":
            i,j=c["indices"]
            for l in range(n):
                key=tuple(sorted((i,j,l)))
                cubic[key]=cubic.get(key,Q(0))+2*sum((G[l][m]*a[m] for m in range(n)),Q(0))
    for i in range(n):
        for j in range(n):
            q=sum((G[i][m]*linear[m][j]+linear[m][i]*G[m][j] for m in range(n)),Q(0))
            if q!=-2*nu*D[i][j]:
                raise ArithmeticError("linear Lyapunov identity failed")
    cubic={k:a for k,a in cubic.items() if a}
    E=_quad(G,x)
    C=sum((Q(ns._norm(k))**(-order-1) for k in support),Q(0))
    valid=not cubic
    result["metric"]={"gram":_pack_matrix(G),"dissipation_gram":_pack_matrix(D),
                      "metric_psd":psd,"spectral_gap_psd":gap,
                      "support":[list(k) for k in support],"gap":lam,
                      "initial_quadratic_value":pack(E),
                      "cubic_obstruction":[{"powers_indices":list(k),"coefficient":pack(a)}
                                           for k,a in sorted(cubic.items())],
                      "time_metric_exponential_rate":pack(2*nu*lam),
                      "weighted_cauchy_constant":pack(C),
                      "reference_integrated_Y0_squared_upper":pack(C*E/(2*nu)) if valid else None,
                      "scope":"fluctuation_metric_mean_removed"}
    result["status"]="global_lyapunov" if valid else "metric_cubic_obstructed"
    return result


def verify_lyapunov(basis,reference,viscosity,order,c):
    try:
        return c==lyapunov(basis,reference,viscosity,order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def perturbation(initial,basis,reference,viscosity,metric_order=0,radius=None,bits=64,orders=None):
    """Global critical perturbation around a certified invariant nonlinear ODE.

    The means must match. The common constant advection acts by an
    imaginary Fourier multiplier and contributes no critical norm growth.
    """
    u,v=local._initial(initial),local._initial(reference)
    nu=rational(viscosity)
    if nu<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive viscosity and precision required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer orders required")
    R=nu/2 if radius is None else rational(radius)
    if not 0<R<nu or _mean(u)!=_mean(v):
        raise ValueError("strict interior radius and equal means required")
    L=lyapunov(basis,reference,nu,metric_order)
    d=weak._difference(u,v)
    I=anis._interval(d,None,Q(1),-1,bits)
    M=I[1]
    result={"version":"ns-invariant-perturbation/v1","initial":local._pack(u),
            "reference_lyapunov":L,"radius":pack(R),"bits":bits,"orders":orders[:],
            "initial_critical_distance":anis._bounds(I),
            "initial_l2_distance_squared":pack(sum((ns._norm2(a) for a in d.values()),Q(0))),
            "status":"reference_or_metric_obstructed","envelope":None}
    if L["status"]!="global_lyapunov":
        return result
    J=unpack(L["metric"]["reference_integrated_Y0_squared_upper"])
    delta=nu-R
    A=2*J/delta
    n=(2*A).__ceil__()
    success=near._strict_dyadic(M,n,R)
    B=(Q(0) if M==0 else 2*(M+R*A)/delta) if success else None
    Z=R*B if success else None
    total=2*(J+Z) if success else None
    higher=[]
    if success:
        for s in orders:
            C=2**(s+1)
            exponent=C*C*total/(2*nu)
            higher.append({"order":s,
                           "initial_norm":anis._bounds(anis._interval(_fluctuation(u),None,Q(1),s,bits)),
                           "gronwall_exponent":pack(exponent),
                           "dyadic_growth_exponent":(2*exponent).__ceil__()})
    result["envelope"]={"reference_integral_upper":pack(J),"margin":pack(delta),
                        "gronwall_exponent":pack(A),"dyadic_exponent":n,
                        "strict_barrier":success,
                        "perturbation_integrated_Y1_bound":pack(B) if success else None,
                        "perturbation_integrated_Y0_squared_bound":pack(Z) if success else None,
                        "total_fluctuation_integrated_Y0_squared_bound":pack(total) if success else None,
                        "higher_order_bounds":higher}
    result["status"]="global_invariant_perturbation" if success else "inconclusive"
    return result


def verify_perturbation(initial,basis,reference,viscosity,metric_order,radius,bits,orders,c):
    try:
        return c==perturbation(initial,basis,reference,viscosity,metric_order,radius,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def discover(initial,basis,reference,viscosity,metric_orders,radius=None,bits=64,orders=None):
    """Select the smallest certified reference integral among supplied metrics."""
    if type(metric_orders) is not list or not metric_orders:
        raise ValueError("nonempty metric order list required")
    attempts=[perturbation(initial,basis,reference,viscosity,s,radius,bits,orders)
              for s in metric_orders]
    admitted=[i for i,c in enumerate(attempts) if c["status"]=="global_invariant_perturbation"]
    selected=min(admitted,key=lambda i:unpack(attempts[i]["envelope"]["reference_integral_upper"])) if admitted else None
    return {"version":"ns-invariant-metric-discovery/v1","attempts":attempts,
            "selected":selected,"status":"sufficient_criterion_found" if selected is not None else "unresolved"}


def verify_discovery(initial,basis,reference,viscosity,metric_orders,radius,bits,orders,c):
    try:
        return c==discover(initial,basis,reference,viscosity,metric_orders,radius,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def refine(initial,basis,reference,viscosity,bits=16,orders=None):
    """Fair lazy search over metric orders, dyadic radii and precision."""
    nu=rational(viscosity)
    if nu<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive viscosity and precision required")
    for stage in count(1):
        for s in range(stage):
            for level in range(1,stage-s+1):
                precision=bits*2**(stage-s-level)
                for j in range(1,2**level,2):
                    c=perturbation(initial,basis,reference,nu,s,nu*Q(j,2**level),precision,orders)
                    done=c["status"]=="global_invariant_perturbation"
                    yield c
                    if done:
                        return


def _inner(f,g):
    return sum((ns._inner(a,g.get(key,ns._V)) for key,a in f.items()),Q(0))


def _solve(A,b):
    """Exact elimination for the positive definite full energy Gram matrix."""
    n=len(b)
    rows=[row[:]+[z] for row,z in zip(A,b)]
    for j in range(n):
        p=next((i for i in range(j,n) if rows[i][j]),None)
        if p is None:
            raise ArithmeticError("singular independent basis Gram matrix")
        rows[j],rows[p]=rows[p],rows[j]
        d=rows[j][j]
        rows[j]=[x/d for x in rows[j]]
        for i in range(n):
            if i!=j and rows[i][j]:
                d=rows[i][j]
                rows[i]=[a-d*c for a,c in zip(rows[i],rows[j])]
    return [row[-1] for row in rows]


def project_reference(initial,basis,viscosity):
    """Discover a reference by exact L2 projection into a closed span.

    The nearest L2 point is not necessarily optimal in the critical norm.
    If its mean differs, report incompatibility; do not change the data.
    """
    closure=geo.invariant_subspace(basis,[],viscosity)
    u=local._initial(initial)
    result={"version":"ns-invariant-reference-projection/v1",
            "initial":local._pack(u),"closure":closure,"reference":None,
            "coordinates":None,"distance_squared":None,"status":"span_obstructed"}
    if closure["status"]!="global_invariant_ODE":
        return result
    fields=[local._initial(f) for f in basis]
    G=[[unpack(x) for x in row] for row in closure["energy_gram"]]
    x=_solve(G,[_inner(u,f) for f in fields])
    v=geo._sum_fields(*(geo._scale_field(f,a) for f,a in zip(fields,x)))
    d=weak._difference(u,v)
    if any(_inner(d,f) for f in fields) or _inner(u,u)!=_inner(v,v)+_inner(d,d):
        raise ArithmeticError("orthogonal reference projection failed")
    result.update(reference=local._pack(v),coordinates=[pack(a) for a in x],
                  distance_squared=pack(_inner(d,d)),
                  status="projected_reference" if _mean(u)==_mean(v) else "mean_incompatible")
    return result


def verify_projection(initial,basis,viscosity,c):
    try:
        return c==project_reference(initial,basis,viscosity)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def discover_projected(initial,basis,viscosity,metric_orders,radius=None,bits=64,orders=None):
    p=project_reference(initial,basis,viscosity)
    c=None
    if p["status"]=="projected_reference":
        c=discover(initial,basis,geo._unpack_field(p["reference"]),viscosity,
                   metric_orders,radius,bits,orders)
    return {"version":"ns-projected-reference-discovery/v1","projection":p,
            "metrics":c,"status":"sufficient_criterion_found"
            if c is not None and c["status"]=="sufficient_criterion_found" else "unresolved"}


def verify_projected(initial,basis,viscosity,metric_orders,radius,bits,orders,c):
    try:
        return c==discover_projected(initial,basis,viscosity,metric_orders,radius,bits,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
