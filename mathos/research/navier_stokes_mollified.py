"""Divergence-preserving rational smoothing for periodic Navier–Stokes.

The regularized equation transports u by J u, not by u.
Fixed-regularization Galerkin defect bounds and the zero-regularization
limit are distinct. Analytic arguments are documented, not kernel refined.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont
from mathos.research import navier_stokes_nonlocal_pressure as p
from mathos.research import navier_stokes_weak_compactness as w
from mathos.research import navier_stokes_suitable_energy as s


def _params(epsilon,power):
    e=rational(epsilon)
    if e<=0 or type(power) is not int or power<1:
        raise ValueError("positive regularization and integer power required")
    return e,power


def _smooth(f,e,m):
    return {(k,j):ns._vscale(a,(1+e*ns._norm(k))**(-m))
            for (k,j),a in f.items()}


def _smoothing_constant(e):
    # sum (1+|k|^2)^-2 <64; J : L2 -> L-infinity
    return 64*max(Q(1),1/e)**2


def smoothing(velocity,epsilon,horizon,power=1):
    e,m=_params(epsilon,power)
    T=rational(horizon)
    if T<=0:
        raise ValueError("positive horizon required")
    u=local._read(velocity)
    a=_smooth(u,e,m)
    d=w._difference(u,a)
    U,A,D=w._pair(u,u,T),w._pair(a,a,T),w._pair(d,d,T)
    G=w._pair(u,u,T,gradient=True)
    if not (0<=A<=U and 0<=D<=m*e*G):
        raise ArithmeticError("smoothing comparison failed")
    # Re-read to check solenoidality and reality after smoothing.
    if local._read(cont._rows(a))!=a:
        raise ArithmeticError("smoothing structure failed")
    return {"version":"ns-resolvent-smoothing/v1","velocity":local._pack(u),
            "epsilon":pack(e),"power":m,"horizon":pack(T),
            "advecting_velocity":local._pack(a),"input_l2_squared":pack(U),
            "smoothed_l2_squared":pack(A),"difference_l2_squared":pack(D),
            "gradient_l2_squared":pack(G),"difference_squared_upper":pack(m*e*G),
            "L2_to_Linfinity_squared_bound":pack(_smoothing_constant(e))}


def verify_smoothing(velocity,epsilon,horizon,power,c):
    try:
        return c==smoothing(velocity,epsilon,horizon,power)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _residual(u,a,nu):
    r=local._bilinear(a,u)
    for (k,j),v in u.items():
        local._accumulate(r,(k,j),ns._vscale(v,nu*ns._norm(k)))
        if j:
            local._accumulate(r,(k,j-1),ns._vscale(v,j))
    return r


def _pressure(u,a):
    """p = sum R_i R_j (u_i a_j), not p(u,u)."""
    out={}
    for i in range(3):
        for j in range(3):
            f=p._product(s._component(u,i),s._component(a,j))
            for key,z in p._transform(f,i,j).items():
                p._add(out,key,z)
    return out


def _project(f,N):
    return {key:a for key,a in f.items() if max(map(abs,key[0]))<=N}


def _cutoff(N):
    if type(N) is not int or N<0:
        raise ValueError("nonnegative integer Galerkin cutoff required")
    return N


def taylor(initial,viscosity,epsilon,degree,cutoff,power=1):
    """Generate exact projected ODE Taylor coefficients, not an exact path."""
    e,m=_params(epsilon,power)
    N=_cutoff(cutoff)
    nu=rational(viscosity)
    if nu<=0 or type(degree) is not int or degree<0:
        raise ValueError("positive viscosity and nonnegative degree required")
    u=_project(local._initial(initial),N)
    for j in range(degree):
        # Only degree j in the residual determines coefficient j+1.
        r=_project(_residual(u,_smooth(u,e,m),nu),N)
        for (k,h),a in r.items():
            if h==j:
                local._accumulate(u,(k,j+1),ns._vscale(a,-Q(1,j+1)))
    return cont._rows(u)


def _defect_bound(E,G,T,K,P,L,N):
    # ||Q_N(phi u)||_2^2 and ||Q_N P div(u tensor Ju)||_2^2.
    tail=2*(P*P*G+L*L*T*E)/(N+1)**2
    nonlinear=K*E*G
    return tail,nonlinear,tail*nonlinear


def budget(initial,viscosity,epsilon,horizon,cutoff_root,cutoff,power=1):
    """Uniform exact regularized Galerkin budgets and local defect decay."""
    e,m=_params(epsilon,power)
    N=_cutoff(cutoff)
    nu,T=map(rational,(viscosity,horizon))
    b=w.galerkin_budget(initial,nu,T)
    E,G=unpack(b["sup_l2_squared"]),unpack(b["integrated_gradient_squared"])
    phi=p._product(p._scalar(cutoff_root),p._scalar(cutoff_root))
    P=s._abs_bound(phi,T)
    L=sum((s._abs_bound(s._derivative(phi,i),T) for i in (1,2,3)),Q(0))
    K=_smoothing_constant(e)
    H,R,F=_defect_bound(E,G,T,K,P,L,N)
    return {"version":"ns-regularized-galerkin-budget/v1","budget":b,
            "epsilon":pack(e),"power":m,"cutoff":N,
            "cutoff_root":p._pack(p._scalar(cutoff_root)),
            "weight_sup_bound":pack(P),"gradient_sup_bound":pack(L),
            "advector_sup_squared_bound":pack(K*E),
            "smoothing_difference_l2_squared_bound":pack(m*e*G),
            "pressure_l2_squared_bound":pack(T*K*E*E),
            "weighted_velocity_tail_squared_bound":pack(H),
            "discarded_residual_squared_bound":pack(R),
            "local_defect_work_squared_bound":pack(F),
            "scope":"exact_regularized_Galerkin_ODEs_fixed_epsilon"}


def verify_budget(initial,viscosity,epsilon,horizon,cutoff_root,cutoff,power,c):
    try:
        return c==budget(initial,viscosity,epsilon,horizon,cutoff_root,cutoff,power)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def certify(velocity,cutoff_root,viscosity,epsilon,horizon,cutoff,power=1):
    """Check full regularized residual, pressure, local work and leakage.

    In contrast to budget(), this computes actual polynomial quantities,
    so it never invokes the exact-ODE energy law for a Taylor candidate.
    """
    e,m=_params(epsilon,power)
    N=_cutoff(cutoff)
    nu,T=map(rational,(viscosity,horizon))
    if min(nu,T)<=0:
        raise ValueError("positive viscosity and horizon required")
    u=local._read(velocity)
    if _project(u,N)!=u:
        raise ValueError("velocity outside Galerkin cube")
    a=_smooth(u,e,m)
    r=_residual(u,a,nu)
    lo=_project(r,N)
    hi=w._difference(r,lo)
    chi=p._scalar(cutoff_root)
    phi=p._product(chi,chi)
    v,adv=s._components(u),s._components(a)
    pr=_pressure(u,a)
    # Independently verify the pressure cancels the non-solenoidal
    # part of the full advective term.
    raw={}
    for (k,j),b in a.items():
        for (l,h),c in u.items():
            key=tuple(x+y for x,y in zip(k,l)),j+h
            z=ns._i(ns._dot(l,b))
            local._accumulate(raw,key,tuple(ns._mul(z,x) for x in c))
    for (k,j),b in pr.items():
        local._accumulate(raw,(k,j),tuple(ns._i(ns._scale(b,x)) for x in k))
    if raw!=local._bilinear(a,u):
        raise ArithmeticError("regularized pressure reconstruction failed")
    energy=s._scale(s._dot(v,v),Q(1,2))
    weighted=p._product(phi,energy)
    start,end=s._at(weighted,Q(0)),s._at(weighted,T)
    diss=nu*s._integrate(p._product(phi,s._dot(s._gradient(v),s._gradient(v))),T)
    linear=s._integrate(p._product(energy,s._sum(s._derivative(phi,0),
                                                s._scale(s._laplace(phi),nu))),T)
    grad=[s._derivative(phi,i) for i in (1,2,3)]
    cubic=s._integrate(p._product(energy,s._dot(adv,grad)),T)
    flux=s._integrate(p._product(pr,s._dot(v,grad)),T)
    def work(f):
        return s._integrate(p._product(phi,s._dot(v,s._components(f))),T)
    L,H=work(lo),work(hi)
    if min(start,end,diss)<0 or end-start+diss!=linear+cubic+flux+L+H:
        raise ArithmeticError("regularized local energy identity failed")
    E=w._sup_squared(u,T)
    G=w._pair(u,u,T,gradient=True)
    P=s._abs_bound(phi,T)
    W=sum((s._abs_bound(g,T) for g in grad),Q(0))
    K=_smoothing_constant(e)
    tail,nonlinear,F=_defect_bound(E,G,T,K,P,W,N)
    actual=w._pair(hi,hi,T)
    if actual>nonlinear or H*H>F:
        raise ArithmeticError("regularized leakage bound failed")
    ordinary=local._residual(u,nu)
    mismatch=w._difference(ordinary,r)
    diff=w._pair(mismatch,mismatch,T,-3)
    bound=64*E*m*e*G
    if diff>bound:
        raise ArithmeticError("zero-regularization residual bound failed")
    return {"version":"ns-regularized-local-energy/v1","velocity":local._pack(u),
            "cutoff_root":p._pack(chi),"viscosity":pack(nu),"epsilon":pack(e),
            "horizon":pack(T),"cutoff":N,"power":m,
            "advector":local._pack(a),"pressure":p._pack(pr),
            "resolved_residual":local._pack(lo),"discarded_residual":local._pack(hi),
            "initial_energy":pack(start),"final_energy":pack(end),
            "viscous_dissipation":pack(diss),"linear_cutoff_work":pack(linear),
            "advected_energy_flux":pack(cubic),"pressure_flux":pack(flux),
            "resolved_work":pack(L),"discarded_work":pack(H),
            "discarded_residual_squared":pack(actual),
            "discarded_work_squared_upper":pack(F),
            "ordinary_residual_difference_Hminus3_squared":pack(diff),
            "ordinary_residual_difference_squared_upper":pack(bound),
            "scope":"exact_regularized_Galerkin_polynomial" if not lo else "polynomial_candidate"}


def verify(velocity,cutoff_root,viscosity,epsilon,horizon,cutoff,power,c):
    try:
        return c==certify(velocity,cutoff_root,viscosity,epsilon,horizon,cutoff,power)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
