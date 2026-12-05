"""Full Fourier-time vorticity and enstrophy identities for NS candidates."""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local


def _curl(f):
    out={}
    for (k,j),v in f.items():
        cross=tuple(ns._i(ns._add(ns._scale(v[(i+2)%3],k[(i+1)%3]),
                                  ns._scale(v[(i+1)%3],-k[(i+2)%3])))
                    for i in range(3))
        local._accumulate(out,(k,j),cross)
    return out


def _advection(f,g):
    out={}
    for (p,j),v in f.items():
        for (q,i),w in g.items():
            k=tuple(a+b for a,b in zip(p,q))
            a=ns._i(ns._dot(q,v))
            local._accumulate(out,(k,j+i),tuple(ns._mul(a,z) for z in w))
    return out


def _pair(f,g,T,gradient=False):
    return sum((ns._inner(v,w)*T**(j+i+1)/(j+i+1)*(ns._norm(k) if gradient else 1)
                for (k,j),v in f.items() for (l,i),w in g.items() if k==l),Fraction(0))


def _end_norm(f,T):
    values={}
    for (k,j),v in f.items():
        local._accumulate(values,(k,0),ns._vscale(v,T**j))
    return sum((ns._norm2(v) for v in values.values()),Fraction(0))


def certify(approximation,viscosity,horizon):
    """Check the full vorticity identity and integrated enstrophy balance.

    The approximation need not solve NS. Its curl residual appears
    explicitly in the balance and cannot be ignored.
    """
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0:
        raise ValueError("positive viscosity and horizon required")
    v=local._read(approximation)
    w=_curl(v)
    a=_advection(v,w)
    stretch=_advection(w,v)
    r=_curl(local._residual(v,nu))
    lhs=dict(a)
    for key,z in stretch.items():
        local._accumulate(lhs,key,ns._vscale(z,-1))
    for (k,j),z in w.items():
        local._accumulate(lhs,(k,j),ns._vscale(z,nu*ns._norm(k)))
        if j:
            local._accumulate(lhs,(k,j-1),ns._vscale(z,j))
    if lhs!=r:
        raise ArithmeticError("vorticity residual identity failed")
    start=_end_norm(w,Fraction(0))/2
    end=_end_norm(w,T)/2
    transport=_pair(w,a,T)
    diss=nu*_pair(w,w,T,True)
    production=_pair(w,stretch,T)
    defect=_pair(w,r,T)
    if transport or end-start+diss-production!=defect:
        raise ArithmeticError("enstrophy balance failed")
    return {"version":"ns-vorticity-balance/v1","approximation":local._pack(v),
            "viscosity":pack(nu),"horizon":pack(T),"vorticity":local._pack(w),
            "stretching":local._pack(stretch),"curl_residual":local._pack(r),
            "initial_enstrophy":pack(start),"final_enstrophy":pack(end),
            "transport_pairing":pack(transport),"viscous_dissipation":pack(diss),
            "stretching_production":pack(production),"defect_pairing":pack(defect),
            "status":"approximation_balance"}


def verify(approximation,viscosity,horizon,c):
    try:
        return c==certify(approximation,viscosity,horizon)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
