"""A posteriori local mild-solution certificates for u_t=nu*u_xx+u^2 on T.

The represented approximations are real even finite Fourier polynomials
with rational time-polynomial coefficients. The fixed-point estimate is
in the entire infinite weighted Wiener space, not a Galerkin truncation.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack


def _field(rows):
    if type(rows) is not list:
        raise ValueError("expected Fourier coefficient rows")
    f={}
    for row in rows:
        if (type(row) is not dict or set(row)!={"k","coefficients"}
                or type(row["k"]) is not int or type(row["coefficients"]) is not list
                or not row["coefficients"]):
            raise ValueError("invalid Fourier row")
        k=row["k"]
        if k in f:
            raise ValueError("duplicate Fourier mode")
        f[k]=[rational(x) for x in row["coefficients"]]
    if any(f.get(-k,[])!=v for k,v in f.items()):
        raise ValueError("real even Fourier symmetry required")
    return {(k,j):v for k,cs in f.items() for j,v in enumerate(cs) if v}


def _initial(rows):
    f=_field(rows)
    if any(j for k,j in f):
        raise ValueError("initial data must be constant in time")
    return f


def _rows(f):
    modes={}
    for (k,j),v in f.items():
        if v:
            modes.setdefault(k,{})[j]=v
    return [{"k":k,"coefficients":[pack(cs.get(j,0)) for j in range(max(cs)+1)]}
            for k,cs in sorted(modes.items())]


def _add(f,k,j,v):
    key=(k,j)
    x=f.get(key,0)+v
    if x:
        f[key]=x
    else:
        f.pop(key,None)


def _residual(f,nu):
    r={}
    for (k,j),v in f.items():
        if j:
            _add(r,k,j-1,j*v)
        _add(r,k,j,nu*k*k*v)
    # Full product: no truncation of high modes or time degree.
    for (k,j),a in f.items():
        for (l,i),b in f.items():
            _add(r,k+l,j+i,-a*b)
    return r


def _norm(f,T,s):
    return sum((abs(v)*(1+abs(k))**s*T**j for (k,j),v in f.items()),Fraction(0))


def _parameters(viscosity,horizon,radius,order):
    nu,T,R=map(rational,(viscosity,horizon,radius))
    if nu<=0 or T<=0 or R<=0 or type(order) is not int or order<0:
        raise ValueError("positive viscosity, horizon and radius; natural weight order required")
    return nu,T,R,order


def certify(initial,approximation,viscosity,horizon,radius,order=0):
    """Certify a mild solution in the closed radius-R ball around v.

    The heat semigroup is contractive on weighted l1. For weight
    w(k)=(1+|k|)^s, w(k+l)<=w(k)w(l), so convolution is a Banach
    algebra product. The defect of the mild map at v is bounded by
    initial mismatch + T times the full differential residual.
    """
    nu,T,R,s=_parameters(viscosity,horizon,radius,order)
    u0,v=_initial(initial),_field(approximation)
    residual=_residual(v,nu)
    mismatch=dict(u0)
    for (k,j),a in v.items():
        if not j:
            _add(mismatch,k,0,-a)
    V=_norm(v,T,s)
    E=_norm(residual,T,s)
    I=_norm(mismatch,T,s)
    defect=I+T*E
    image=defect+T*(2*V+R)*R
    q=2*T*(V+R)
    return {"version":"semilinear-heat-mild/v1","initial":_rows(u0),
            "approximation":_rows(v),"viscosity":pack(nu),"horizon":pack(T),
            "radius":pack(R),"order":s,"residual":_rows(residual),
            "initial_error":pack(I),"approximation_bound":pack(V),
            "residual_bound":pack(E),"defect_bound":pack(defect),
            "ball_image_bound":pack(image),"contraction_factor":pack(q),
            "status":"local_mild_solution" if image<=R and q<1 else "inconclusive"}


def verify(initial,approximation,viscosity,horizon,radius,order,certificate):
    try:
        return certificate==certify(initial,approximation,viscosity,horizon,radius,order)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def taylor(initial,viscosity,degree):
    """Construct the exact formal time Taylor polynomial through degree d.

    Each coefficient includes all convolution modes. The polynomial is
    not a solution until the a posteriori conditions are independently checked.
    """
    nu=rational(viscosity)
    if nu<=0 or type(degree) is not int or degree<0:
        raise ValueError("positive viscosity and natural degree required")
    f=_initial(initial)
    layers=[{k:v for (k,j),v in f.items()}]
    for n in range(degree):
        nxt={k:-nu*k*k*v for k,v in layers[n].items()}
        for j in range(n+1):
            for k,a in layers[j].items():
                for l,b in layers[n-j].items():
                    nxt[k+l]=nxt.get(k+l,0)+a*b
        layer={k:v/(n+1) for k,v in nxt.items() if v}
        layers.append(layer)
        f.update({(k,n+1):v for k,v in layer.items()})
    modes={}
    for (k,j),v in f.items():
        modes.setdefault(k,{})[j]=v
    return [{"k":k,"coefficients":[str(cs.get(j,0)) for j in range(max(cs)+1)]}
            for k,cs in sorted(modes.items())]


def weak_residual(initial,approximation,viscosity,horizon,test):
    """Exact integrated spatial L2 residual against a finite time-polynomial test.

    Fourier normalization is (2*pi)^-1 integral; real even coefficients
    make the spatial pairing a sum over all signed modes. This is a
    differential residual moment, not a weak-solution existence proof.
    """
    _initial(initial)
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0:
        raise ValueError("positive viscosity and horizon required")
    r=_residual(_field(approximation),nu)
    w=_field(test)
    return pack(sum((a*b*T**(j+i+1)/(j+i+1)
                     for (k,j),a in r.items() for (l,i),b in w.items() if k==l),Fraction(0)))
