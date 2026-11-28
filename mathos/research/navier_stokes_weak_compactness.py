"""Quantitative Fourier-time compactness and pressure limit certificates.

Exact rational witnesses for periodic fields. Uniform family assumptions
and weak-solution limit arguments are separated from finite replay.
"""
from fractions import Fraction as Q
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_nonlocal_pressure as pressure
from mathos.research.navier_stokes_partial_regularity import _root_upper


def _pair(f,g,T,order=0,gradient=False,start=Q(0)):
    groups={}
    for (k,j),a in g.items():
        groups.setdefault(k,[]).append((j,a))
    return sum((Q(1+ns._norm(k))**order*(ns._norm(k) if gradient else 1)*
                ns._inner(a,b)*(T**(j+i+1)-start**(j+i+1))/(j+i+1)
                for (k,j),a in f.items() for i,b in groups.get(k,[])),Q(0))


def _derivative(f):
    return {(k,j-1):ns._vscale(a,j) for (k,j),a in f.items() if j}


def _difference(f,g):
    d=dict(f)
    for key,a in g.items():
        local._accumulate(d,key,ns._vscale(a,-1))
    return d


def _sup_squared(f,T):
    """Pointwise Parseval upper bound using component absolute majorants."""
    groups={}
    for (k,j),a in f.items():
        q=groups.setdefault(k,[Q(0)]*6)
        for i,(x,y) in enumerate(a):
            q[2*i]+=abs(x)*T**j
            q[2*i+1]+=abs(y)*T**j
    return sum((x*x for q in groups.values() for x in q),Q(0))


def field_bounds(velocity,horizon):
    T=rational(horizon)
    if T<=0:
        raise ValueError("positive horizon required")
    v=local._read(velocity)
    dt=_derivative(v)
    return {"version":"ns-fourier-time-bounds/v1","velocity":local._pack(v),"horizon":pack(T),
            "sup_l2_squared":pack(_sup_squared(v,T)),
            "integrated_l2_squared":pack(_pair(v,v,T)),
            "integrated_gradient_squared":pack(_pair(v,v,T,gradient=True)),
            "integrated_time_derivative_Hminus3_squared":pack(_pair(dt,dt,T,-3))}


def verify_field_bounds(velocity,horizon,c):
    try:
        return c==field_bounds(velocity,horizon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def galerkin_budget(initial,viscosity,horizon):
    """Uniform budgets for exact unforced symmetric orthogonal Galerkin ODEs.

    No assertion that a supplied time polynomial solves an ODE.
    The estimate uses the documented energy and Fourier inequalities.
    """
    nu,T=map(rational,(viscosity,horizon))
    if min(nu,T)<=0:
        raise ValueError("positive viscosity and horizon required")
    f=local._initial(initial)
    E=sum((ns._norm2(a) for a in f.values()),Q(0))
    G=E/(2*nu)
    D=T*(2*nu*nu*E+128*E*E)
    return {"version":"ns-galerkin-compactness-budget/v1","initial":local._pack(f),
            "viscosity":pack(nu),"horizon":pack(T),"sup_l2_squared":pack(E),
            "integrated_gradient_squared":pack(G),
            "integrated_time_derivative_Hminus3_squared":pack(D),
            "scope":"exact_symmetric_orthogonal_galerkin_solutions"}


def verify_galerkin_budget(initial,viscosity,horizon,c):
    try:
        return c==galerkin_budget(initial,viscosity,horizon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _ceil_sqrt(x):
    n=isqrt(x.numerator//x.denominator)
    return n+int(n*n<x)


def compactness(horizon,energy,gradient,derivative,epsilon):
    """Quantitative finite-dimensional approximation of an energy-bounded family.

    Energy is the squared L-infinity_t L2 bound, gradient and derivative
    are integrated squared bounds in L2 and H^-3 respectively.
    The returned dimension is symbolic; no cube or time mesh is allocated.
    """
    T,E,G,D,e=map(rational,(horizon,energy,gradient,derivative,epsilon))
    if min(T,e)<=0 or min(E,G,D)<0:
        raise ValueError("positive horizon/tolerance and nonnegative budgets required")
    N=_ceil_sqrt(4*G/(e*e))
    W=(1+3*N*N)**3
    cells=max(1,_ceil_sqrt(4*T*T*W*D/(e*e)))
    tail=G/(N+1)**2
    time=T*T*W*D/(cells*cells)
    if tail+time>=e*e:
        raise ArithmeticError("compactness bound failed")
    return {"version":"ns-spacetime-compactness/v1","horizon":pack(T),
            "energy":pack(E),"gradient":pack(G),"derivative":pack(D),"epsilon":pack(e),
            "cutoff":N,"time_cells":cells,"real_dimension_upper":6*(2*N+1)**3*cells,
            "projected_l2_squared_bound":pack(T*E),
            "spatial_error_squared":pack(tail),"temporal_error_squared":pack(time),
            "total_error_squared":pack(tail+time),
            "scope":"uniform_family_budget_hypothesis"}


def verify_compactness(horizon,energy,gradient,derivative,epsilon,c):
    try:
        return c==compactness(horizon,energy,gradient,derivative,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def galerkin_compactness(initial,viscosity,horizon,epsilon):
    b=galerkin_budget(initial,viscosity,horizon)
    c=compactness(horizon,unpack(b["sup_l2_squared"]),
                  unpack(b["integrated_gradient_squared"]),
                  unpack(b["integrated_time_derivative_Hminus3_squared"]),epsilon)
    return {"version":"ns-galerkin-spacetime-compactness/v1","budget":b,"projection":c}


def verify_galerkin_compactness(initial,viscosity,horizon,epsilon,c):
    try:
        return c==galerkin_compactness(initial,viscosity,horizon,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _average(v,a,b,N):
    out={}
    for (k,j),z in v.items():
        if max(map(abs,k))<=N:
            local._accumulate(out,(k,0),ns._vscale(z,(b**(j+1)-a**(j+1))/((j+1)*(b-a))))
    return out


def project_cell(velocity,horizon,cutoff,cells,index):
    """Replay one exact time-cell average and its orthogonal L2 error."""
    T=rational(horizon)
    if (T<=0 or any(type(x) is not int for x in (cutoff,cells,index))
            or cutoff<0 or cells<1 or not 0<=index<cells):
        raise ValueError("invalid time-cell projection")
    v=local._read(velocity)
    a,b=T*index/cells,T*(index+1)/cells
    p=_average(v,a,b,cutoff)
    error=_difference(v,p)
    norm=_pair(v,v,b,start=a)
    projected=_pair(p,p,b,start=a)
    actual=_pair(error,error,b,start=a)
    if actual!=norm-projected or actual<0:
        raise ArithmeticError("orthogonal projection failed")
    dt=_derivative(v)
    tail=_pair(v,v,b,gradient=True,start=a)/(cutoff+1)**2
    temporal=(b-a)**2*(1+3*cutoff**2)**3*_pair(dt,dt,b,-3,start=a)
    if actual>tail+temporal:
        raise ArithmeticError("projection approximation bound failed")
    return {"version":"ns-time-cell-projection/v1","velocity":local._pack(v),
            "horizon":pack(T),"cutoff":cutoff,"cells":cells,"index":index,
            "interval":[pack(a),pack(b)],"average":local._pack(p),
            "input_squared":pack(norm),"projected_squared":pack(projected),
            "error_squared":pack(actual),"spatial_bound":pack(tail),"temporal_bound":pack(temporal)}


def verify_cell(velocity,horizon,cutoff,cells,index,c):
    try:
        return c==project_cell(velocity,horizon,cutoff,cells,index)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _scalar_negative_norm(f,T):
    # Preserve rational negative powers instead of Python int ** negative.
    v={key:(a,ns._Z,ns._Z) for key,a in f.items()}
    return _pair(v,v,T,-2)


def nonlinear_stability(first,second,horizon,bits=64):
    """Exact pairwise tensor/pressure discrepancy and strong-L2 majorants.

    Negative Sobolev stability does not require a uniform L4 bound.
    Weak L2 pressure convergence additionally requires such a bound.
    """
    T=rational(horizon)
    if T<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive horizon and precision required")
    u,v=local._read(first),local._read(second)
    d=_difference(u,v)
    D=_pair(d,d,T)
    E=max(_sup_squared(u,T),_sup_squared(v,T))
    A,B=_pair(u,u,T),_pair(v,v,T)
    L=_root_upper(A,bits)+_root_upper(B,bits)
    tensor_l1=L*_root_upper(D,bits)
    p,F=pressure._pressure(u)
    q,G=pressure._pressure(v)
    for key,z in q.items():
        pressure._add(p,key,ns._neg(z))
    diffs=[]
    for i in range(3):
        for j in range(3):
            f=dict(F[i][j])
            for key,z in G[i][j].items():
                pressure._add(f,key,ns._neg(z))
            diffs.append(f)
    tensor=sum((_scalar_negative_norm(f,T) for f in diffs),Q(0))
    actual=_scalar_negative_norm(p,T)
    bound=256*E*D
    if not 0<=actual<=tensor<=bound:
        raise ArithmeticError("negative Sobolev stability failed")
    return {"version":"ns-weak-pressure-stability/v1","first":local._pack(u),
            "second":local._pack(v),"horizon":pack(T),"bits":bits,
            "velocity_l2_difference_squared":pack(D),"uniform_energy_bound":pack(E),
            "tensor_spacetime_l1_upper":pack(tensor_l1),
            "tensor_Hminus2_l2_squared":pack(tensor),"pressure_Hminus2_l2_squared":pack(actual),
            "negative_norm_squared_upper":pack(bound),
            "pressure_difference":pressure._pack(p),
            "scope":"pairwise_exact_not_sequence_convergence"}


def verify_stability(first,second,horizon,bits,c):
    try:
        return c==nonlinear_stability(first,second,horizon,bits)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def weak_residual(velocity,test,viscosity,horizon):
    """Exact distributional momentum pairing with a solenoidal polynomial test.

    Tests must vanish at both time endpoints. Nonzero residual is
    retained; one test cannot prove a distributional PDE.
    """
    nu,T=map(rational,(viscosity,horizon))
    if min(nu,T)<=0:
        raise ValueError("positive viscosity and horizon required")
    v,w=local._read(velocity),local._read(test)
    for t in (Q(0),T):
        end={}
        for (k,j),z in w.items():
            local._accumulate(end,(k,0),ns._vscale(z,t**j))
        if end:
            raise ValueError("test must vanish at both time endpoints")
    temporal=-_pair(v,_derivative(w),T)
    diffusion=nu*_pair(v,w,T,gradient=True)
    nonlinear=_pair(local._bilinear(v,v),w,T)
    residual=_pair(local._residual(v,nu),w,T)
    if temporal+diffusion+nonlinear!=residual:
        raise ArithmeticError("distributional pairing failed")
    return {"version":"ns-weak-momentum-pairing/v1","velocity":local._pack(v),"test":local._pack(w),
            "viscosity":pack(nu),"horizon":pack(T),"time_term":pack(temporal),
            "diffusion_term":pack(diffusion),"nonlinear_term":pack(nonlinear),
            "residual_pairing":pack(residual),"scope":"single_solenoidal_test"}


def verify_weak_residual(velocity,test,viscosity,horizon,c):
    try:
        return c==weak_residual(velocity,test,viscosity,horizon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
