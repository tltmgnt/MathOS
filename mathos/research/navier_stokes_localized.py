"""Exact local polynomial Navier-Stokes diagnostics on Euclidean cubes.

Coordinates are (t,x,y,z), with sparse nonnegative exponent tuples.
No periodic identification or finite Fourier truncation is assumed.
"""
from fractions import Fraction as Q
from math import comb
from mathos.research.analytic_intervals import rational,pack

ZERO=(0,0,0,0)


def read(rows):
    if type(rows) is not list:
        raise ValueError("polynomial row list required")
    p={}
    for row in rows:
        if type(row) is not dict or set(row)!={"powers","coefficient"}:
            raise ValueError("invalid polynomial row")
        k=row["powers"]
        if type(k) is not list or len(k)!=4 or any(type(i) is not int or i<0 for i in k):
            raise ValueError("four natural exponents required")
        k=tuple(k)
        if k in p:
            raise ValueError("duplicate monomial")
        p[k]=rational(row["coefficient"])
    return {k:a for k,a in p.items() if a}


def rows(p,packed=False):
    return [{"powers":list(k),"coefficient":pack(a) if packed else str(a)}
            for k,a in sorted(p.items())]


def const(a):
    return {ZERO:Q(a)} if a else {}


def variable(i):
    return {tuple(int(j==i) for j in range(4)):Q(1)}


def add(*ps):
    r={}
    for p in ps:
        for k,a in p.items():
            r[k]=r.get(k,0)+a
    return {k:a for k,a in r.items() if a}


def scale(p,a):
    return {k:v*a for k,v in p.items() if v*a}


def mul(p,q):
    r={}
    for k,a in p.items():
        for l,b in q.items():
            m=tuple(i+j for i,j in zip(k,l))
            r[m]=r.get(m,0)+a*b
    return {k:a for k,a in r.items() if a}


def derivative(p,i):
    return {tuple(n-int(j==i) for j,n in enumerate(k)):a*k[i]
            for k,a in p.items() if k[i]}


def laplace(p):
    return add(*(derivative(derivative(p,i),i) for i in range(1,4)))


def affine(p,offset,scales):
    """Substitute each coordinate by offset_i + scales_i * coordinate_i."""
    out={}
    for k,a in p.items():
        term=const(a)
        for i,n in enumerate(k):
            factor={tuple(j if h==i else 0 for h in range(4)):
                    comb(n,j)*offset[i]**(n-j)*scales[i]**j for j in range(n+1)}
            term=mul(term,factor)
        out=add(out,term)
    return out


def integrate(p,intervals):
    result=Q(0)
    for k,a in p.items():
        for n,(lo,hi) in zip(k,intervals):
            a*= (hi**(n+1)-lo**(n+1))/(n+1)
        result+=a
    return result


def at_time(p,t):
    return affine(p,[t,0,0,0],[0,1,1,1])


def spatial(p,t,r):
    return integrate(at_time(p,t),[(Q(0),Q(1))]+[(-r,r)]*3)


def _velocity(u):
    if type(u) is not list or len(u)!=3:
        raise ValueError("three polynomial components required")
    v=list(map(read,u))
    if add(*(derivative(v[i],i+1) for i in range(3))):
        raise ValueError("velocity must be exactly solenoidal")
    return v


def _residual(v,p,nu,profile=False):
    result=[]
    for i,u in enumerate(v):
        drift=add(scale(u,Q(1,2)),*(scale(mul(variable(j),derivative(u,j)),Q(1,2))
                                      for j in range(1,4))) if profile else derivative(u,0)
        result.append(add(drift,scale(laplace(u),-nu),derivative(p,i+1),
                          *(mul(v[j],derivative(u,j+1)) for j in range(3))))
    return result


def _energy(v):
    return scale(add(*(mul(u,u) for u in v)),Q(1,2))


def _diss(v):
    return add(*(mul(derivative(u,j),derivative(u,j)) for u in v for j in range(1,4)))


def _cutoff(r):
    # Nonnegative on the cube; value and normal derivative vanish on faces.
    phi=const(1)
    for j in range(1,4):
        x=variable(j)
        a=add(const(1),scale(mul(x,x),-1/(r*r)))
        phi=mul(phi,mul(a,a))
    return phi


def _terms(v,p,nu,r,res):
    e=_energy(v)
    phi=_cutoff(r)
    diffusion=scale(mul(e,laplace(phi)),nu)
    transport=mul(add(e,p),add(*(mul(v[j-1],derivative(phi,j)) for j in range(1,4))))
    work=mul(phi,add(*(mul(a,b) for a,b in zip(v,res))))
    return mul(phi,e),scale(mul(phi,_diss(v)),nu),diffusion,transport,work


def localized(velocity,pressure,viscosity,radius,horizon):
    """Exact pressure-aware local energy identity on [-T,0] x [-R,R]^3."""
    nu,R,T=map(rational,(viscosity,radius,horizon))
    if min(nu,R,T)<=0:
        raise ValueError("positive viscosity, radius and horizon required")
    v,p=_velocity(velocity),read(pressure)
    res=_residual(v,p,nu)
    e,d,h,b,w=_terms(v,p,nu,R,res)
    box=[(-T,Q(0))]+[(-R,R)]*3
    initial,final=spatial(e,-T,R),spatial(e,Q(0),R)
    diss,diff,flux,work=(integrate(q,box) for q in (d,h,b,w))
    if final-initial+diss!=diff+flux+work:
        raise ArithmeticError("localized energy identity failed")
    return {"version":"ns-euclidean-local-energy/v1","velocity":[rows(u,True) for u in v],
            "pressure":rows(p,True),"viscosity":pack(nu),"radius":pack(R),"horizon":pack(T),
            "residual":[rows(u,True) for u in res],"initial_energy":pack(initial),
            "final_energy":pack(final),"dissipation":pack(diss),"cutoff_diffusion":pack(diff),
            "pressure_velocity_flux":pack(flux),"residual_work":pack(work),
            "status":"exact_local_solution" if not any(res) else "approximation_balance"}


def verify_localized(velocity,pressure,viscosity,radius,horizon,c):
    try:
        return c==localized(velocity,pressure,viscosity,radius,horizon)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def zoom(velocity,pressure,center,factor):
    """u_d(t,x)=d*u(t0+d^2*t,x0+d*x); pressure scales by d^2."""
    if type(center) is not list or len(center)!=4:
        raise ValueError("four rational center coordinates required")
    c=list(map(rational,center))
    d=rational(factor)
    if d<=0:
        raise ValueError("positive rational zoom required")
    scales=[d*d,d,d,d]
    return [rows(scale(affine(u,c,scales),d)) for u in _velocity(velocity)],rows(
        scale(affine(read(pressure),c,scales),d*d))


def rescaling(velocity,pressure,viscosity,radius,horizon,center,factor):
    """Compare the translated physical cube with the rescaled cube."""
    R,T,d=map(rational,(radius,horizon,factor))
    v,p=zoom(velocity,pressure,center,1)
    w,q=zoom(velocity,pressure,center,d)
    base=localized(v,p,viscosity,R,T)
    scaled=localized(w,q,viscosity,R/d,T/(d*d))
    from mathos.research.analytic_intervals import unpack
    keys=("initial_energy","final_energy","dissipation","cutoff_diffusion",
          "pressure_velocity_flux","residual_work")
    if any(unpack(base[k])!=d*unpack(scaled[k]) for k in keys):
        raise ArithmeticError("Euclidean localized scaling failed")
    nu=rational(viscosity)
    actual=_residual(_velocity(w),read(q),nu)
    expected=[scale(affine(r,[0]*4,[d*d,d,d,d]),d**3)
              for r in _residual(_velocity(v),read(p),nu)]
    if actual!=expected:
        raise ArithmeticError("residual covariance failed")
    return {"version":"ns-euclidean-zoom/v1","center":[pack(x) for x in map(rational,center)],
            "factor":pack(d),"physical":base,"rescaled":scaled,
            "scale_invariant_initial_energy":pack(unpack(base["initial_energy"])/R),
            "scale_invariant_dissipation":pack(unpack(base["dissipation"])/R)}


def verify_rescaling(velocity,pressure,viscosity,radius,horizon,center,factor,c):
    try:
        return c==rescaling(velocity,pressure,viscosity,radius,horizon,center,factor)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
