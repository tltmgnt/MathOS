"""Exact local kinetic-energy identities for periodic Fourier-time NS candidates.

All products include the full convolution. The pressure is reconstructed
from the unprojected advection, and the residual is retained. This
does not certify the local energy inequality for an arbitrary weak
solution, or make a candidate into an exact solution.
"""
from fractions import Fraction
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _acc(a,key,z):
    w=ns._add(a.get(key,ns._Z),z)
    if w==ns._Z:
        a.pop(key,None)
    else:
        a[key]=w


def _add(a,b,s=1):
    out=a.copy()
    for key,z in b.items():
        _acc(out,key,ns._scale(z,s))
    return out


def _mul(a,b):
    out={}
    for (k,j),z in a.items():
        for (l,i),w in b.items():
            _acc(out,(tuple(x+y for x,y in zip(k,l)),j+i),ns._mul(z,w))
    return out


def _d(a,direction):
    out={}
    for (k,j),z in a.items():
        if direction==3:
            if j:
                _acc(out,(k,j-1),ns._scale(z,j))
        else:
            _acc(out,(k,j),ns._scale(ns._i(z),k[direction]))
    return out


def _lap(a):
    return {key:ns._scale(z,-ns._norm(key[0])) for key,z in a.items() if ns._norm(key[0])}


def _sum(parts):
    out={}
    for a in parts:
        out=_add(out,a)
    return out


def _components(f):
    return [{key:v[i] for key,v in f.items() if v[i]!=ns._Z} for i in range(3)]


def _pressure(v):
    # advection is computed without Leray projection.
    from mathos.research.navier_stokes_vorticity import _advection
    out={}
    for (k,j),z in _advection(v,v).items():
        if ns._norm(k):
            _acc(out,(k,j),ns._scale(ns._i(ns._dot(k,z)),Fraction(1,ns._norm(k))))
    return out


def _record(a):
    return [{"k":list(k),"j":j,"z":[pack(z[0]),pack(z[1])]}
            for (k,j),z in sorted(a.items())]


def _read_scalar(rows):
    if type(rows) is not list:
        raise ValueError("scalar Fourier-time rows required")
    a={}
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"k","j","z"}:
            raise ValueError("invalid scalar row")
        k,j=ns._mode(row["k"]),row["j"]
        if type(j) is not int or j<0 or (k,j) in seen:
            raise ValueError("invalid or duplicate time degree")
        seen.add((k,j))
        _acc(a,(k,j),ns._coeff(row["z"]))
    for (k,j),z in a.items():
        if a.get((ns._opposite(k),j),ns._Z)!=ns._conj(z):
            raise ValueError("real test requires conjugate symmetry")
    return a


def _integral(a,T):
    z=ns._sum(ns._scale(v,T**(j+1)/(j+1)) for (k,j),v in a.items() if k==ns._K0)
    if z[1]:
        raise ArithmeticError("nonreal integral")
    return z[0]


def _endpoint(a,t):
    z=ns._sum(ns._scale(v,t**j) for (k,j),v in a.items() if k==ns._K0)
    if z[1]:
        raise ArithmeticError("nonreal endpoint")
    return z[0]


def local_energy(approximation,viscosity,horizon,test_root):
    """Test the local energy identity with phi=psi^2, nonnegative.

    psi is a real Fourier-time polynomial; spatial Haar measure is
    normalized. Time boundary terms are retained rather than imposing
    compact temporal support. The certificate verifies the polynomial
    identity and its integrated test identity independently.
    """
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0:
        raise ValueError("positive viscosity and horizon required")
    v=local._read(approximation)
    u=_components(v)
    residual=_components(local._residual(v,nu))
    p=_pressure(v)
    e=_sum([_add({},_mul(x,x),Fraction(1,2)) for x in u])
    flux=[_mul(_add(e,p),x) for x in u]
    diss=_add({},_sum([_mul(_d(x,i),_d(x,i)) for x in u for i in range(3)]),nu)
    defect=_sum([_mul(x,y) for x,y in zip(u,residual)])
    lhs=_add(_add(_d(e,3),_sum([_d(x,i) for i,x in enumerate(flux)])),_lap(e),-nu)
    lhs=_add(lhs,diss)
    if lhs!=defect:
        raise ArithmeticError("local energy identity failed")
    psi=_read_scalar(test_root)
    phi=_mul(psi,psi)
    end=_endpoint(_mul(e,phi),T)
    start=_endpoint(_mul(e,phi),Fraction(0))
    time_term=_integral(_mul(e,_d(phi,3)),T)
    flux_term=_integral(_sum([_mul(x,_d(phi,i)) for i,x in enumerate(flux)]),T)
    diffusion=nu*_integral(_mul(e,_lap(phi)),T)
    dissipation=_integral(_mul(diss,phi),T)
    work=_integral(_mul(defect,phi),T)
    if dissipation<0 or end-start+dissipation!=time_term+flux_term+diffusion+work:
        raise ArithmeticError("tested energy balance failed")
    return {"schema":"ns-local-energy-identity/v1","approximation":local._pack(v),
            "viscosity":pack(nu),"horizon":pack(T),"test_root":_record(psi),
            "pressure":_record(p),"energy_density":_record(e),
            "flux":[_record(x) for x in flux],"dissipation_density":_record(diss),
            "defect_density":_record(defect),"initial_tested_energy":pack(start),
            "final_tested_energy":pack(end),"tested_dissipation":pack(dissipation),
            "time_term":pack(time_term),"flux_term":pack(flux_term),
            "diffusion_term":pack(diffusion),"residual_work":pack(work),
            "scope":"smooth candidate identity with residual, not a suitable weak solution certificate"}


def verify(approximation,viscosity,horizon,test_root,c):
    try:
        return _same(c,local_energy(approximation,viscosity,horizon,test_root))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
