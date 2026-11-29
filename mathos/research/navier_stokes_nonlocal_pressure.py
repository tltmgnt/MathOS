"""Exact periodic double Riesz transforms and nonlocal pressure.

All coefficients are Gaussian rationals. Parseval norms use normalized
torus measure. L2/Sobolev bounds extend by density; no explicit general
Lp Calderon-Zygmund constant is asserted.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont


def _add(f,key,z):
    x=ns._add(f.get(key,ns._Z),z)
    if x==ns._Z:
        f.pop(key,None)
    else:
        f[key]=x


def _scalar(rows):
    if type(rows) is not list:
        raise ValueError("scalar row list required")
    f={}
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"k","j","a"}:
            raise ValueError("invalid scalar row")
        k,j=ns._mode(row["k"]),row["j"]
        if type(j) is not int or j<0 or (k,j) in seen:
            raise ValueError("invalid or duplicate time degree")
        seen.add((k,j))
        a=ns._coeff(row["a"])
        if a!=ns._Z:
            f[k,j]=a
    if any(f.get((ns._opposite(k),j),ns._Z)!=ns._conj(a) for (k,j),a in f.items()):
        raise ValueError("real scalar field required")
    return f


def _rows(f):
    return [{"k":list(k),"j":j,"a":[str(a),str(b)]} for (k,j),(a,b) in sorted(f.items())]


def _pack(f):
    return [{"k":list(k),"j":j,"a":[pack(a),pack(b)]} for (k,j),(a,b) in sorted(f.items())]


def _symbol(k,i,j):
    d=ns._norm(k)
    return -Q(k[i]*k[j],d) if d else Q(0)


def _transform(f,i,j):
    return {key:ns._scale(a,m) for key,a in f.items()
            if (m:=_symbol(key[0],i,j))}


def _norm(f,T,s):
    """Integrated squared H^s norm, retaining time cross terms."""
    groups={}
    for (k,j),a in f.items():
        groups.setdefault(k,[]).append((j,a))
    return sum(((1+ns._norm(k))**s*(a[0]*b[0]+a[1]*b[1])*
                T**(j+i+1)/(j+i+1)
                for k,terms in groups.items() for j,a in terms for i,b in terms),Q(0))


def _orders(orders):
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer Sobolev orders required")
    return orders[:]


def _indices(i,j):
    if any(type(x) is not int or not 0<=x<3 for x in (i,j)):
        raise ValueError("coordinate indices must be 0, 1 or 2")


def multiplier(field,i,j,horizon,orders):
    _indices(i,j)
    T=rational(horizon)
    if T<=0:
        raise ValueError("positive horizon required")
    s=_orders(orders)
    f=_scalar(field)
    g=_transform(f,i,j)
    bounds=[]
    for m in s:
        a,b=_norm(f,T,m),_norm(g,T,m)
        if not 0<=b<=a:
            raise ArithmeticError("multiplier norm bound failed")
        bounds.append({"order":m,"input_squared":pack(a),"output_squared":pack(b)})
    return {"version":"periodic-double-riesz/v1","input":_pack(f),"output":_pack(g),
            "indices":[i,j],"horizon":pack(T),"bounds":bounds,
            "scope":"L2_and_integer_Hs_contraction"}


def verify_multiplier(field,i,j,horizon,orders,c):
    try:
        return c==multiplier(field,i,j,horizon,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _tensor(v):
    fields=[[{} for j in range(3)] for i in range(3)]
    for (p,j),a in v.items():
        for (q,h),b in v.items():
            k=tuple(x+y for x,y in zip(p,q))
            for i in range(3):
                for z in range(3):
                    _add(fields[i][z],(k,j+h),ns._mul(a[i],b[z]))
    return fields


def _pressure(v):
    tensor=_tensor(v)
    p={}
    for i in range(3):
        for j in range(3):
            for key,a in _transform(tensor[i][j],i,j).items():
                _add(p,key,a)
    return p,tensor


def pressure(velocity,viscosity,horizon,orders):
    """Zero-mean pressure from the full tensor convolution.

    Check the pressure Poisson equation, unprojected residual identity
    and the tensor-to-scalar H^s norm-one estimate.
    """
    nu,T=map(rational,(viscosity,horizon))
    if min(nu,T)<=0:
        raise ValueError("positive viscosity and horizon required")
    orders=_orders(orders)
    v=local._read(velocity)
    p,tensor=_pressure(v)
    nonlinear={}
    source={}
    for i in range(3):
        for j in range(3):
            for (k,h),a in tensor[i][j].items():
                _add(source,(k,h),ns._scale(a,k[i]*k[j]))
                term=tuple(ns._i(ns._scale(a,k[j])) if z==i else ns._Z for z in range(3))
                local._accumulate(nonlinear,(k,h),term)
    lap={key:ns._scale(a,-ns._norm(key[0])) for key,a in p.items()}
    if lap!=source:
        raise ArithmeticError("pressure Poisson identity failed")
    r=dict(nonlinear)
    for (k,j),a in v.items():
        local._accumulate(r,(k,j),ns._vscale(a,nu*ns._norm(k)))
        if j:
            local._accumulate(r,(k,j-1),ns._vscale(a,j))
    for (k,j),a in p.items():
        local._accumulate(r,(k,j),tuple(ns._i(ns._scale(a,x)) for x in k))
    if r!=local._residual(v,nu):
        raise ArithmeticError("projected residual reconstruction failed")
    bounds=[]
    for s in orders:
        a=sum((_norm(f,T,s) for row in tensor for f in row),Q(0))
        b=_norm(p,T,s)
        if not 0<=b<=a:
            raise ArithmeticError("tensor multiplier contraction failed")
        bounds.append({"order":s,"tensor_squared":pack(a),"pressure_squared":pack(b)})
    return {"version":"ns-nonlocal-periodic-pressure/v1","velocity":local._pack(v),
            "pressure":_pack(p),"poisson_source":_pack(source),"residual":local._pack(r),
            "viscosity":pack(nu),"horizon":pack(T),"bounds":bounds,
            "scope":"zero_mean_periodic_pressure"}


def verify_pressure(velocity,viscosity,horizon,orders,c):
    try:
        return c==pressure(velocity,viscosity,horizon,orders)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _product(f,g):
    out={}
    for (k,j),a in f.items():
        for (h,i),b in g.items():
            _add(out,(tuple(x+y for x,y in zip(k,h)),j+i),ns._mul(a,b))
    return out


def commutator(field,cutoff,i,j,horizon,high_cutoff):
    """Exact [R_i R_j, chi] and high-frequency L2 localization estimate.

    chi is time-independent. For input supported outside the cube N,
    ||[M,chi] f||_L2 <= 4/(N+1) sum_h |h|_1 |chi_h|_1 ||f||_L2.
    """
    _indices(i,j)
    T=rational(horizon)
    if T<=0 or type(high_cutoff) is not int or high_cutoff<0:
        raise ValueError("positive horizon and natural cutoff required")
    f,g=_scalar(field),_scalar(cutoff)
    if any(j for k,j in g) or any(max(map(abs,k))<=high_cutoff for k,j in f):
        raise ValueError("static localization and high-mode input required")
    a=_transform(_product(g,f),i,j)
    for key,z in _product(g,_transform(f,i,j)).items():
        _add(a,key,ns._neg(z))
    L=sum((sum(map(abs,k))*(abs(x)+abs(y)) for (k,j),(x,y) in g.items()),Q(0))
    factor=4*L/(high_cutoff+1)
    I,O=_norm(f,T,0),_norm(a,T,0)
    if not 0<=O<=factor*factor*I:
        raise ArithmeticError("localization error bound failed")
    return {"version":"periodic-riesz-commutator/v1","input":_pack(f),"cutoff":_pack(g),
            "indices":[i,j],"horizon":pack(T),"high_cutoff":high_cutoff,
            "commutator":_pack(a),"operator_bound":pack(factor),
            "input_l2_squared":pack(I),"output_l2_squared":pack(O),
            "scope":"high_frequency_periodic_L2"}


def verify_commutator(field,cutoff,i,j,horizon,high_cutoff,c):
    try:
        return c==commutator(field,cutoff,i,j,horizon,high_cutoff)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def continuation_pressure(initial,viscosity,order,steps,certificate):
    """Pressure reconstruction and norm uncertainty on a replayed mild prefix.

    The pressure difference in weighted Wiener norm is <= 2 U e,
    by the double multiplier symbol bound and tensor convolution.
    """
    if not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("valid continuation chain required")
    records=[]
    integrated=Q(0)
    for record,step in zip(certificate["steps"],steps):
        c=record["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(record["end"])-unpack(record["start"])
        U=unpack(c["uniform_norm_bound"])
        e=unpack(c["outgoing_error"])
        error=2*U*e
        integrated+=T*error**2
        records.append({"index":record["index"],
                        "nominal":pressure(step["approximation"],viscosity,T,[0]),
                        "uniform_pressure_error":pack(error)})
    return {"version":"ns-continuation-pressure/v1","chain":certificate,
            "covered_until":certificate["covered_until"],"slabs":records,
            "integrated_pressure_l2_error_squared":pack(integrated),
            "scope":"zero_mean_pressure_on_certified_prefix_only"}


def verify_continuation_pressure(initial,viscosity,order,steps,certificate,c):
    try:
        return c==continuation_pressure(initial,viscosity,order,steps,certificate)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
