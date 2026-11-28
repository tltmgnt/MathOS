"""Local 3D periodic Navier-Stokes mild and Galerkin convergence certificates.

Exact Gaussian rational time-polynomial approximations; all residual
modes are retained. The mathematical implications of the bounds use
the documented Wiener-space semigroup argument, not a Lean refinement.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns


def _accumulate(f,key,v):
    w=ns._vadd(f.get(key,ns._V),v)
    if w==ns._V:
        f.pop(key,None)
    else:
        f[key]=w


def _read(rows):
    if type(rows) is not list:
        raise ValueError("expected Fourier-time rows")
    f={}
    seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"k","j","u"}:
            raise ValueError("invalid Fourier-time row")
        k,j=ns._mode(row["k"]),row["j"]
        if type(j) is not int or j<0 or (k,j) in seen:
            raise ValueError("invalid or duplicate time degree")
        seen.add((k,j))
        v=row["u"]
        if type(v) not in (list,tuple) or len(v)!=3:
            raise ValueError("three velocity components required")
        v=tuple(ns._coeff(z) for z in v)
        if v!=ns._V:
            f[k,j]=v
    for (k,j),v in f.items():
        if ns._dot(k,v)!=ns._Z:
            raise ValueError("non-solenoidal coefficient")
        if f.get((ns._opposite(k),j),ns._V)!=tuple(ns._conj(z) for z in v):
            raise ValueError("conjugate symmetry required")
    return f


def _initial(rows):
    f=_read(rows)
    if any(j for k,j in f):
        raise ValueError("initial data must have time degree zero")
    return f


def _pack(f):
    return [{"k":list(k),"j":j,"u":[[pack(a),pack(b)] for a,b in v]}
            for (k,j),v in sorted(f.items())]


def _weight(k,s):
    return (1+sum(map(abs,k)))**s


def _bound(f,T,s):
    # Complex l1 on each of the three vector components.
    return sum((_weight(k,s)*T**j*sum(abs(a)+abs(b) for a,b in v)
                for (k,j),v in f.items()),Fraction(0))


def _bilinear(f,g):
    result={}
    for (p,j),v in f.items():
        for (q,i),w in g.items():
            k=tuple(a+b for a,b in zip(p,q))
            # Divergence form agrees with advective form for solenoidal v.
            a=ns._i(ns._dot(k,v))
            term=tuple(ns._mul(a,z) for z in w)
            _accumulate(result,(k,j+i),ns._project(k,term))
    return result


def _residual(f,nu):
    r=_bilinear(f,f)
    for (k,j),v in f.items():
        _accumulate(r,(k,j),ns._vscale(v,nu*ns._norm(k)))
        if j:
            _accumulate(r,(k,j-1),ns._vscale(v,j))
    return r


def certify(initial,approximation,viscosity,horizon,radius,smoothing,order=1):
    """Certify a local solution and Galerkin stability in weighted Wiener norm.

    H=smoothing bounds the integrated heat/Leray/divergence operator:
    H >= 6 sqrt(T/nu). Its squared inequality is checked rationally.
    """
    nu,T,R,H=map(rational,(viscosity,horizon,radius,smoothing))
    if min(nu,T,R,H)<=0 or type(order) is not int or order<0:
        raise ValueError("positive parameters and natural order required")
    if H*H*nu<36*T:
        raise ValueError("insufficient smoothing bound")
    f,v=_initial(initial),_read(approximation)
    residual=_residual(v,nu)
    mismatch=dict(f)
    for (k,j),a in v.items():
        if j==0:
            _accumulate(mismatch,(k,j),ns._vscale(a,-1))
    V,E,I=(_bound(x,T,order) for x in (v,residual,mismatch))
    D=I+T*E
    image=D+H*(2*V+R)*R
    q=2*H*(V+R)
    return {"version":"ns-wiener-mild/v1","initial":_pack(f),"approximation":_pack(v),
            "viscosity":pack(nu),"horizon":pack(T),"radius":pack(R),
            "smoothing":pack(H),"order":order,"residual":_pack(residual),
            "initial_error":pack(I),"approximation_bound":pack(V),
            "residual_bound":pack(E),"defect":pack(D),"ball_image_bound":pack(image),
            "contraction_factor":pack(q),"solution_bound":pack(V+R),
            "status":"local_mild_solution" if image<=R and q<1 else "inconclusive"}


def verify(initial,approximation,viscosity,horizon,radius,smoothing,order,c):
    try:
        return c==certify(initial,approximation,viscosity,horizon,radius,smoothing,order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def taylor(initial,viscosity,degree,*,cutoff=None):
    """Full or cubic Galerkin Taylor coefficients, not exact time trajectories."""
    nu=rational(viscosity)
    if nu<=0 or type(degree) is not int or degree<0:
        raise ValueError("positive viscosity and natural degree required")
    if cutoff is not None and (type(cutoff) is not int or cutoff<0):
        raise ValueError("invalid cutoff")
    def retained(k):
        return cutoff is None or max(map(abs,k))<=cutoff
    f={(k,j):v for (k,j),v in _initial(initial).items() if retained(k)}
    layers=[{k:v for (k,j),v in f.items()}]
    for n in range(degree):
        nxt={(k,0):ns._vscale(v,-nu*ns._norm(k)) for k,v in layers[n].items()}
        for j in range(n+1):
            a={(k,0):v for k,v in layers[j].items()}
            b={(k,0):v for k,v in layers[n-j].items()}
            for (k,_),v in _bilinear(a,b).items():
                if retained(k):
                    _accumulate(nxt,(k,0),ns._vscale(v,-1))
        layer={k:ns._vscale(v,Fraction(1,n+1)) for (k,_),v in nxt.items() if v!=ns._V}
        layers.append(layer)
        f.update({(k,n+1):v for k,v in layer.items()})
    return [{"k":list(k),"j":j,"u":[[str(a),str(b)] for a,b in v]}
            for (k,j),v in sorted(f.items())]


def convergence(initial,approximation,viscosity,horizon,radius,smoothing,order,c,cutoff,lower_order=0):
    """Uniform error for the exact Galerkin trajectories on the common horizon.

    P_N projects onto the cube |k|_infinity<=N. It must retain the
    approximation. Initial data are P_N u0. In the weaker norm,
    ||u-u_N|| <= ||(1-P_N)u|| + q||u-u_N||.
    """
    if not verify(initial,approximation,viscosity,horizon,radius,smoothing,order,c):
        raise ValueError("invalid mild certificate")
    if c["status"]!="local_mild_solution":
        raise ValueError("successful local mild certificate required")
    if (type(cutoff) is not int or cutoff<0 or type(lower_order) is not int
            or not 0<=lower_order<order):
        raise ValueError("natural cutoff and strictly weaker weight required")
    if any(max(map(abs,k))>cutoff for k,j in _read(approximation)):
        raise ValueError("cutoff must retain approximation support")
    q=unpack(c["contraction_factor"])
    tail=unpack(c["solution_bound"])/((cutoff+2)**(order-lower_order))
    return {"version":"ns-galerkin-continuum/v1","mild":c,"cutoff":cutoff,
            "lower_order":lower_order,"tail_bound":pack(tail),
            "uniform_error_bound":pack(tail/(1-q)),
            "status":"conditional_galerkin_convergence"}


def verify_convergence(initial,approximation,viscosity,horizon,radius,smoothing,order,c,cutoff,lower_order,witness):
    try:
        return witness==convergence(initial,approximation,viscosity,horizon,radius,
                                    smoothing,order,c,cutoff,lower_order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def convergence_modulus(initial,approximation,viscosity,horizon,radius,smoothing,order,c,epsilon,lower_order=0):
    """Smallest admissible cube cutoff for the strict uniform error bound."""
    e=rational(epsilon)
    if e<=0:
        raise ValueError("positive tolerance required")
    minimum=max((max(map(abs,k)) for k,j in _read(approximation)),default=0)
    def at(n):
        return convergence(initial,approximation,viscosity,horizon,radius,smoothing,order,c,n,lower_order)
    first=at(minimum)
    # Reuse the verified input; the subsequent search only evaluates
    # the decreasing rational error majorant.
    B=unpack(c["solution_bound"])/(1-unpack(c["contraction_factor"]))
    def sufficient(n):
        return B<e*(n+2)**(order-lower_order)
    if sufficient(minimum):
        w=first
    else:
        lo,hi=minimum,max(1,minimum*2)
        while not sufficient(hi):
            lo,hi=hi,2*hi
        while hi-lo>1:
            mid=(lo+hi)//2
            if sufficient(mid):
                hi=mid
            else:
                lo=mid
        w=at(hi)
    return {"version":"ns-galerkin-modulus/v1","epsilon":pack(e),"convergence":w}


def verify_modulus(initial,approximation,viscosity,horizon,radius,smoothing,order,c,epsilon,lower_order,w):
    try:
        return w==convergence_modulus(initial,approximation,viscosity,horizon,radius,
                                     smoothing,order,c,epsilon,lower_order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
