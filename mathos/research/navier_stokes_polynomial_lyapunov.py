"""Sparse exact polynomial Lyapunov and SOS certificates for invariant NS ODEs.

A failed SOS identity is not a proof of negativity. Rational point
counterexamples have a separate status. No maximum degree is imposed.
"""
from fractions import Fraction as Q
from itertools import count,product
from math import prod
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_interactions as geo
from mathos.research import navier_stokes_lyapunov as ly
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_engine as ns


def _key(k,n):
    if type(k) not in (list,tuple) or len(k)!=n or any(type(i) is not int or i<0 for i in k):
        raise ValueError("invalid monomial")
    return tuple(k)


def read(rows,n):
    if type(n) is not int or n<0 or type(rows) is not list:
        raise ValueError("invalid polynomial")
    f={}
    seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"powers","coefficient"}:
            raise ValueError("invalid term")
        k=_key(r["powers"],n)
        if k in seen:
            raise ValueError("duplicate monomial")
        seen.add(k)
        a=rational(r["coefficient"])
        if a:
            f[k]=a
    return f


def rows(f,packed=False):
    return [{"powers":list(k),"coefficient":pack(a) if packed else str(a)}
            for k,a in sorted(f.items()) if a]


def add(*fs):
    g={}
    for f in fs:
        for k,a in f.items():
            g[k]=g.get(k,Q(0))+a
            if not g[k]:
                del g[k]
    return g


def scale(f,a):
    return {k:a*b for k,b in f.items() if a*b}


def mul(f,g):
    h={}
    for k,a in f.items():
        for l,b in g.items():
            m=tuple(x+y for x,y in zip(k,l))
            h[m]=h.get(m,Q(0))+a*b
    return {k:a for k,a in h.items() if a}


def power(f,m,n):
    if type(m) is not int or m<0:
        raise ValueError("natural degree required")
    g={(0,)*n:Q(1)}
    while m:
        if m%2:
            g=mul(g,f)
        m//=2
        if m:
            f=mul(f,f)
    return g


def derivative(f,i):
    return {k[:i]+(k[i]-1,)+k[i+1:]:a*k[i] for k,a in f.items() if k[i]}


def evaluate(f,x):
    return sum((a*prod(t**m for t,m in zip(x,k)) for k,a in f.items()),Q(0))


def _monomial(n,indices):
    k=[0]*n
    for i in indices:
        k[i]+=1
    return tuple(k)


def _quadratic(A):
    n=len(A)
    return add(*({ _monomial(n,(i,j)):A[i][j]} for i in range(n) for j in range(n) if A[i][j]))


def _gram_sos(A):
    """Convert exact LDL of a PSD quadratic matrix to weighted squares."""
    cert=ly._psd(A)
    if cert is None:
        raise ValueError("matrix not PSD")
    n=len(A)
    L=[[unpack(a) for a in row] for row in cert["L"]["entries"]]
    return [(d,{_monomial(n,(i,)):L[i][j] for i in range(n) if L[i][j]})
            for j,d in enumerate(map(unpack,cert["D"])) if d]


def _sos_product(a,b):
    return [(w*z,mul(f,g)) for w,f in a for z,g in b if w*z]


def _sos_power(a,m,n):
    g=[(Q(1),{(0,)*n:Q(1)})]
    while m:
        if m%2:
            g=_sos_product(g,a)
        m//=2
        if m:
            a=_sos_product(a,a)
    return g


def _sos_rows(a):
    return [{"weight":str(w),"polynomial":rows(f)} for w,f in a if w and f]


def _sos_read(a,n):
    if type(a) is not list:
        raise ValueError("SOS witness list required")
    out=[]
    for term in a:
        if type(term) is not dict or set(term)!={"weight","polynomial"}:
            raise ValueError("invalid SOS square")
        w=rational(term["weight"])
        if w<0:
            raise ValueError("negative square weight")
        f=read(term["polynomial"],n)
        if w and f:
            out.append((w,f))
    return out


def _sos_value(a):
    return add(*(scale(mul(f,f),w) for w,f in a))


def gram_certificate(polynomial,n,monomials,gram):
    """Check an arbitrary rational PSD Gram representation p=z^T G z."""
    f=read(polynomial,n)
    if type(monomials) is not list or type(gram) is not list:
        raise ValueError("monomial list and Gram matrix required")
    keys=[_key(k,n) for k in monomials]
    m=len(keys)
    if len(set(keys))!=m or len(gram)!=m or any(type(row) is not list or len(row)!=m for row in gram):
        raise ValueError("invalid Gram shape")
    A=[[rational(a) for a in row] for row in gram]
    if any(A[i][j]!=A[j][i] for i in range(m) for j in range(m)):
        raise ValueError("symmetric Gram required")
    g=add(*({tuple(x+y for x,y in zip(keys[i],keys[j])):A[i][j]}
            for i in range(m) for j in range(m) if A[i][j]))
    ldl=ly._psd(A)
    return {"version":"polynomial-sos-gram/v1","dimension":n,"polynomial":rows(f,True),
            "monomials":[list(k) for k in keys],"gram":ly._pack_matrix(A),"ldl":ldl,
            "identity_residual":rows(add(f,scale(g,-1)),True),
            "status":"sos_verified" if ldl is not None and f==g else "inconclusive"}


def verify_gram(polynomial,n,monomials,gram,c):
    try:
        return c==gram_certificate(polynomial,n,monomials,gram)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _ode(closure):
    n=closure["dimension"]
    F=[{} for _ in range(n)]
    x=None
    for c in closure["checks"]:
        a=list(map(unpack,c["coordinates"]))
        if c["operation"]=="initial":
            x=a
        else:
            k=_monomial(n,c["indices"])
            for i,z in enumerate(a):
                F[i]=add(F[i],{k:z} if z else {})
    return F,x


def _setup(basis,reference,viscosity,order):
    if type(order) is not int or order<0:
        raise ValueError("natural Sobolev order required")
    nu=rational(viscosity)
    closure=geo.invariant_subspace(basis,reference,nu)
    if closure["status"]!="global_invariant_ODE":
        raise ValueError("closed invariant reference required")
    F,x=_ode(closure)
    fields=[local._initial(f) for f in basis]
    D=ly._gram(fields,order+1)
    support={k for f in fields for k,j in f if k!=ns._K0}
    C=sum((Q(ns._norm(k))**(-order-1) for k in support),Q(0))
    return closure,F,x,D,C


def certify(basis,reference,viscosity,polynomial,positivity,decay,*,order=0,
            dissipation_rate=1,level=None,multiplier=None):
    """Verify V>=0 and -L_F V >= c D on V<=level (or globally).

    Positivity and decay are weighted rational square lists. If level
    is supplied, the optional multiplier is SOS and the exact identity
    is -L_F V-cD=S0+S1*(level-V). The reference is already global.
    """
    closure,F,x,D,C=_setup(basis,reference,viscosity,order)
    n=len(F)
    V=read(polynomial,n)
    rate=rational(dissipation_rate)
    R=None if level is None else rational(level)
    if rate<=0 or (R is not None and R<0) or (R is None and multiplier is not None):
        raise ValueError("positive dissipation rate and valid sublevel required")
    P,S=_sos_read(positivity,n),_sos_read(decay,n)
    T=_sos_read([] if multiplier is None else multiplier,n)
    dV=add(*(mul(derivative(V,i),f) for i,f in enumerate(F)))
    target=add(scale(dV,-1),scale(_quadratic(D),-rate))
    rhs=_sos_value(S)
    if R is not None:
        rhs=add(rhs,mul(_sos_value(T),add({(0,)*n:R},scale(V,-1))))
    p_gap=add(V,scale(_sos_value(P),-1))
    d_gap=add(target,scale(rhs,-1))
    initial=evaluate(V,x)
    valid=not p_gap and not d_gap and (R is None or initial<=R)
    return {"version":"ns-polynomial-lyapunov/v1","closure":closure,"order":order,
            "polynomial":rows(V,True),"degree":max(map(sum,V),default=0),
            "vector_field":[rows(f,True) for f in F],"lie_derivative":rows(dV,True),
            "dissipation":rows(_quadratic(D),True),"dissipation_rate":pack(rate),
            "level":None if R is None else pack(R),"initial_value":pack(initial),
            "positivity":_sos_rows(P),"decay":_sos_rows(S),"multiplier":_sos_rows(T),
            "positivity_identity_residual":rows(p_gap,True),
            "decay_identity_residual":rows(d_gap,True),
            "reference_integrated_Y0_squared_upper":pack(C*initial/rate) if valid else None,
            "status":"lyapunov_verified" if valid else "inconclusive",
            "scope":"finite_invariant_ODE_and_documented_integration_argument"}


def verify(basis,reference,viscosity,polynomial,positivity,decay,c,**kwargs):
    try:
        return c==certify(basis,reference,viscosity,polynomial,positivity,decay,**kwargs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def synthesize(basis,reference,viscosity,order,degree,weight=1):
    """Construct V=E+weight*E^degree and its exact SOS witnesses."""
    if type(degree) is not int or degree<1:
        raise ValueError("positive polynomial power required")
    w,nu=map(rational,(weight,viscosity))
    if w<0:
        raise ValueError("nonnegative composition weight required")
    L=ly.lyapunov(basis,reference,nu,order)
    if L["status"]!="global_lyapunov":
        return {"version":"ns-polynomial-composition/v1","quadratic":L,
                "power":degree,"weight":pack(w),"certificate":None,"status":"unresolved"}
    G=[[unpack(x) for x in r] for r in L["metric"]["gram"]]
    D=[[unpack(x) for x in r] for r in L["metric"]["dissipation_gram"]]
    n=len(G)
    E=_quadratic(G)
    A,B=_gram_sos(G),_gram_sos(D)
    V=add(E,scale(power(E,degree,n),w))
    P=A+[(w*a,f) for a,f in _sos_power(A,degree,n)] if w else A
    S=[(2*nu*w*degree*a,f) for a,f in _sos_product(B,_sos_power(A,degree-1,n))] if w else []
    c=certify(basis,reference,nu,rows(V),_sos_rows(P),_sos_rows(S),
              order=order,dissipation_rate=2*nu)
    if c["status"]!="lyapunov_verified":
        raise ArithmeticError("generated composition failed")
    return {"version":"ns-polynomial-composition/v1","quadratic":L,"power":degree,
            "weight":pack(w),"certificate":c,"status":"lyapunov_verified"}


def verify_synthesis(basis,reference,viscosity,order,degree,weight,c):
    try:
        return c==synthesize(basis,reference,viscosity,order,degree,weight)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def discover(basis,reference,viscosity):
    """Fair diagonal search of Sobolev orders and positive composition powers."""
    for stage in count(0):
        for order in range(stage+1):
            yield synthesize(basis,reference,viscosity,order,stage-order+1)


def counterexamples(basis,reference,viscosity,polynomial,*,order=0,
                    dissipation_rate=1,level=None):
    """Lazy rational-point refutation of the actual Lyapunov inequalities.

    A strict violation is a genuine point counterexample. Absence of
    a witness in any finite prefix is inconclusive. Boundary-only
    violations need not be found by rational sampling.
    """
    _,F,_,D,_=_setup(basis,reference,viscosity,order)
    n=len(F)
    V=read(polynomial,n)
    c=rational(dissipation_rate)
    R=None if level is None else rational(level)
    if c<=0 or (R is not None and R<0):
        raise ValueError("invalid dissipation rate or level")
    derivative_gap=add(scale(add(*(mul(derivative(V,i),f) for i,f in enumerate(F))),-1),
                       scale(_quadratic(D),-c))
    for height in count(1):
        for denom in range(1,height+1):
            for numerators in product(range(-height,height+1),repeat=n):
                if max([denom]+[abs(k) for k in numerators])!=height:
                    continue
                x=[Q(k,denom) for k in numerators]
                value=evaluate(V,x)
                gap=evaluate(derivative_gap,x)
                kind="negative_functional" if value<0 else "decay_violation" if gap<0 and (R is None or value<=R) else None
                if kind:
                    yield {"point":[pack(a) for a in x],"value":pack(value),
                           "decay_gap":pack(gap),"status":kind}
                    return
        yield {"height":height,"status":"unresolved"}


def gram_search(polynomial,n,monomials):
    """Solve coefficient matching, then enumerate rational Gram free variables.

    Every rational Gram solution on the supplied monomial list is
    eventually considered if search continues. Irrational-only PSD
    solutions and failure of rational PSD feasibility may not terminate.
    """
    f=read(polynomial,n)
    if type(monomials) is not list:
        raise ValueError("monomial list required")
    keys=[_key(k,n) for k in monomials]
    if len(keys)!=len(set(keys)):
        raise ValueError("distinct monomials required")
    m=len(keys)
    entries=[(i,j) for i in range(m) for j in range(i,m)]
    sums=[tuple(x+y for x,y in zip(keys[i],keys[j])) for i,j in entries]
    equations=sorted(set(sums)|set(f))
    A=[[Q((1 if i==j else 2) if k==s else 0)
        for (i,j),s in zip(entries,sums)]+[f.get(k,Q(0))] for k in equations]
    p=[]
    for j in range(len(entries)):
        i=len(p)
        pivot=next((h for h in range(i,len(A)) if A[h][j]),None)
        if pivot is None:
            continue
        A[i],A[pivot]=A[pivot],A[i]
        d=A[i][j]
        A[i]=[a/d for a in A[i]]
        for h in range(len(A)):
            if h!=i and A[h][j]:
                d=A[h][j]
                A[h]=[a-d*b for a,b in zip(A[h],A[i])]
        p.append(j)
    if any(not any(row[:-1]) and row[-1] for row in A):
        yield {"status":"coefficient_identity_impossible","scope":"specified_monomial_basis"}
        return
    free=[j for j in range(len(entries)) if j not in p]
    def candidate(values):
        x=[Q(0)]*len(entries)
        for j,z in zip(free,values):
            x[j]=z
        for i,j in enumerate(p):
            x[j]=A[i][-1]-sum((A[i][h]*x[h] for h in free),Q(0))
        G=[[Q(0)]*m for _ in range(m)]
        for (i,j),z in zip(entries,x):
            G[i][j]=G[j][i]=z
        return gram_certificate(polynomial,n,monomials,G)
    c=candidate([Q(0)]*len(free))
    done=c["status"]=="sos_verified"
    yield c
    if done or not free:
        return
    for height in count(1):
        for denom in range(1,height+1):
            for nums in product(range(-height,height+1),repeat=len(free)):
                if not any(nums) or max([denom]+[abs(i) for i in nums])!=height:
                    continue
                c=candidate([Q(i,denom) for i in nums])
                done=c["status"]=="sos_verified"
                yield c
                if done:
                    return


def gram_squares(polynomial,n,monomials,gram):
    """Convert a verified Gram identity to the square-list proof format."""
    c=gram_certificate(polynomial,n,monomials,gram)
    if c["status"]!="sos_verified":
        raise ValueError("verified Gram required")
    L=[[unpack(a) for a in row] for row in c["ldl"]["L"]["entries"]]
    keys=[tuple(k) for k in monomials]
    squares=[(d,{k:L[i][j] for i,k in enumerate(keys) if L[i][j]})
             for j,d in enumerate(map(unpack,c["ldl"]["D"])) if d]
    if _sos_value(squares)!=read(polynomial,n):
        raise ArithmeticError("Gram square reconstruction failed")
    return _sos_rows(squares)


def perturbation(initial,basis,reference,viscosity,polynomial,positivity,decay,
                 *,radius=None,bits=64,orders=None,**kwargs):
    """Reuse a polynomial Lyapunov mass budget in the critical barrier."""
    from mathos.research import navier_stokes_anisotropic as anis
    from mathos.research import navier_stokes_near_invariant as near
    from mathos.research import navier_stokes_weak_compactness as weak
    u,v=local._initial(initial),local._initial(reference)
    nu=rational(viscosity)
    if nu<=0 or type(bits) is not int or bits<1:
        raise ValueError("positive viscosity and precision required")
    R=nu/2 if radius is None else rational(radius)
    if not 0<R<nu or ly._mean(u)!=ly._mean(v):
        raise ValueError("strict interior radius and equal means required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer orders required")
    c=certify(basis,reference,nu,polynomial,positivity,decay,**kwargs)
    I=anis._interval(weak._difference(u,v),None,Q(1),-1,bits)
    M=I[1]
    out={"version":"ns-polynomial-perturbation/v1","initial":local._pack(u),
         "reference_lyapunov":c,"radius":pack(R),"bits":bits,"orders":orders[:],
         "initial_critical_distance":anis._bounds(I),"envelope":None,
         "status":"lyapunov_inconclusive"}
    if c["status"]!="lyapunov_verified":
        return out
    J=unpack(c["reference_integrated_Y0_squared_upper"])
    delta=nu-R
    A=2*J/delta
    n=(2*A).__ceil__()
    success=near._strict_dyadic(M,n,R)
    B=(Q(0) if not M else 2*(M+R*A)/delta) if success else None
    Z=R*B if success else None
    total=2*(J+Z) if success else None
    higher=[]
    if success:
        for s in orders:
            G=Q(2**(2*s+2))*total/(2*nu)
            higher.append({"order":s,"initial_norm":anis._bounds(anis._interval(ly._fluctuation(u),None,Q(1),s,bits)),
                           "gronwall_exponent":pack(G),"dyadic_growth_exponent":(2*G).__ceil__()})
    out["envelope"]={"reference_integral_upper":pack(J),"margin":pack(delta),
                     "gronwall_exponent":pack(A),"dyadic_exponent":n,
                     "perturbation_integrated_Y1_bound":pack(B) if success else None,
                     "total_fluctuation_integrated_Y0_squared_bound":pack(total) if success else None,
                     "higher_order_bounds":higher}
    out["status"]="global_polynomial_perturbation" if success else "inconclusive"
    return out


def verify_perturbation(initial,basis,reference,viscosity,polynomial,positivity,decay,c,**kwargs):
    try:
        return c==perturbation(initial,basis,reference,viscosity,polynomial,positivity,decay,**kwargs)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
