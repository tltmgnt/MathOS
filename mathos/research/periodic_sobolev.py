"""Quantitative periodic Sobolev and L2 time-space compactness.

Use normalized Haar measure on the 2*pi periodic torus, Fourier
weights lambda_k=1+|k|_2^2, and integer Sobolev orders. The uniform
family assumptions are integral squared H^s and H^-b time derivative
bounds. Certificates provide finite-rank approximation moduli, not
arbitrary subsequence algorithms or a general domain Aubin-Lions theorem.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _nat(v):
    if type(v) is not int or v<0:
        raise ValueError("natural integer required")
    return v


def _first(pred):
    if pred(0):
        return 0
    lo,hi=0,1
    while not pred(hi):
        lo,hi=hi,2*hi
    while hi-lo>1:
        mid=(lo+hi)//2
        if pred(mid):
            hi=mid
        else:
            lo=mid
    return hi


def rellich(d,s,r,energy,epsilon):
    d,s,r=map(_nat,(d,s,r))
    E,e=map(rational,(energy,epsilon))
    if not d or s<=r or E<0 or e<=0:
        raise ValueError("positive dimension, strict Sobolev order gap and valid bounds required")
    N=_first(lambda n: E<e*e/4*(1+(n+1)**2)**(s-r))
    tail=E/Fraction((1+(N+1)**2)**(s-r))
    return {"schema":"periodic-rellich/v1","dimension":d,"orders":[s,r],
            "energy":pack(E),"epsilon":pack(e),"cutoff":N,
            "mode_count":(2*N+1)**d,"tail_squared_bound":pack(tail)}


def verify_rellich(d,s,r,energy,epsilon,c):
    try:
        return _same(c,rellich(d,s,r,energy,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def time_space(d,s,r,b,energy,derivative_energy,horizon,epsilon):
    """Conditional periodic Aubin-Lions (p=2) finite-rank approximation.

    P_N is cubic Fourier projection; Q_M averages each equal time cell.
    Squared error in L2_t H^r is at most spatial tail plus
    (T/M)^2 (1+d*N^2)^(r+b) * derivative_energy.
    """
    c=rellich(d,s,r,energy,epsilon)
    b=_nat(b)
    D,T,e=map(rational,(derivative_energy,horizon,epsilon))
    if D<0 or T<=0:
        raise ValueError("nonnegative derivative energy and positive horizon required")
    N=c["cutoff"]
    factor=(1+d*N*N)**(r+b)
    M=1+_first(lambda j: 4*T*T*factor*D<e*e*(j+1)**2)
    temporal=(T/M)**2*factor*D
    from mathos.research.analytic_intervals import unpack
    total=unpack(c["tail_squared_bound"])+temporal
    if total>=e*e:
        raise ArithmeticError("invalid approximation bound")
    return {"schema":"periodic-time-space-compactness/v1","spatial":c,
            "derivative_order":-b,"derivative_energy":pack(D),"horizon":pack(T),
            "time_cells":M,"retained_weight_factor":factor,
            "time_squared_bound":pack(temporal),"total_squared_bound":pack(total),
            "complex_coordinate_count":M*c["mode_count"]}


def verify_time_space(d,s,r,b,energy,derivative_energy,horizon,epsilon,c):
    try:
        return _same(c,time_space(d,s,r,b,energy,derivative_energy,horizon,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _read(d,rows):
    if type(rows) is not list:
        raise ValueError("expected Fourier-time polynomial rows")
    out={}
    for row in rows:
        if type(row) is not dict or set(row)!={"k","coefficients"}:
            raise ValueError("invalid Fourier row")
        k,cs=row["k"],row["coefficients"]
        if (type(k) is not list or len(k)!=d or any(type(i) is not int for i in k)
                or type(cs) is not list or not cs or tuple(k) in out):
            raise ValueError("invalid or duplicate frequency")
        p=[]
        for z in cs:
            if type(z) is not list or len(z)!=2:
                raise ValueError("Gaussian rational coefficient required")
            p.append(tuple(map(rational,z)))
        while p and p[-1]==(0,0):
            p.pop()
        out[tuple(k)]=p
    for k,p in out.items():
        if [(a,-b) for a,b in p]!=out.get(tuple(-i for i in k),[]):
            raise ValueError("real field requires conjugate symmetry")
    return out


def _integral(p,a,b):
    return tuple(sum((z[j]*(b**(i+1)-a**(i+1))/ (i+1)
                      for i,z in enumerate(p)),Fraction(0)) for j in range(2))


def _energy(p,a,b):
    return sum(((x*u+y*v)*(b**(i+j+1)-a**(i+j+1))/(i+j+1)
                for i,(x,y) in enumerate(p) for j,(u,v) in enumerate(p)),Fraction(0))


def _weight(k,order):
    return Fraction(1+sum(i*i for i in k))**order


def locate(d,s,r,b,energy,derivative_energy,horizon,epsilon,rows,c):
    """Replay membership and exact approximation error for finite real
    Fourier/time-polynomial representatives. All modes are retained in
    the error; the universal family theorem does not assume finite support.
    """
    if not verify_time_space(d,s,r,b,energy,derivative_energy,horizon,epsilon,c):
        raise ValueError("invalid compactness modulus")
    E,D,T=map(rational,(energy,derivative_energy,horizon))
    f=_read(d,rows)
    en=sum((_weight(k,s)*_energy(p,0,T) for k,p in f.items()),Fraction(0))
    de=sum((_weight(k,-b)*_energy([(i*x,i*y) for i,(x,y) in enumerate(p) if i],0,T)
            for k,p in f.items()),Fraction(0))
    if en>E or de>D:
        raise ValueError("represented function exceeds family energy assumptions")
    N,M=c["spatial"]["cutoff"],c["time_cells"]
    h=T/M
    tail=Fraction(0)
    temporal=Fraction(0)
    cells=[]
    for k,p in sorted(f.items()):
        if not p:
            continue
        w=_weight(k,r)
        if max(map(abs,k),default=0)>N:
            tail+=w*_energy(p,0,T)
            continue
        means=[]
        for j in range(M):
            a,z=j*h,(j+1)*h
            x,y=_integral(p,a,z)
            x,y=x/h,y/h
            means.append([pack(x),pack(y)])
            temporal+=w*(_energy(p,a,z)-h*(x*x+y*y))
        cells.append({"k":list(k),"means":means})
    from mathos.research.analytic_intervals import unpack
    if not (0<=tail<=unpack(c["spatial"]["tail_squared_bound"])
            and 0<=temporal<=unpack(c["time_squared_bound"])):
        raise ArithmeticError("exact approximation violates bound")
    return {"schema":"periodic-time-space-location/v1","modulus":c,
            "function":[{"k":list(k),"coefficients":[[pack(a),pack(b)] for a,b in p]}
                        for k,p in sorted(f.items()) if p],
            "energy":pack(en),"derivative_energy":pack(de),
            "cell_averages":cells,"tail_squared":pack(tail),
            "time_squared":pack(temporal),"error_squared":pack(tail+temporal)}


def verify_location(d,s,r,b,energy,derivative_energy,horizon,epsilon,rows,c,w):
    try:
        return _same(w,locate(d,s,r,b,energy,derivative_energy,horizon,epsilon,rows,c))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def product_limit(norm_bound,error):
    """L1 bound for u*v-U*V with all four L2 norms <= B
    and both L2 errors <= e. Also applies to vector tensor products.
    """
    B,e=map(rational,(norm_bound,error))
    if min(B,e)<0:
        raise ValueError("nonnegative bounds required")
    return {"schema":"strong-l2-product-l1/v1","norm_bound":pack(B),
            "error":pack(e),"product_error_bound":pack(2*B*e)}


def verify_product_limit(norm_bound,error,c):
    try:
        return _same(c,product_limit(norm_bound,error))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
