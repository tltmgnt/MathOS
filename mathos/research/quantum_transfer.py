"""Finite positive transfer operators, reflection Gram and gap bounds.

The model is discrete Euclidean time on a finite Hilbert space.
A strictly positive transfer matrix admits a self-adjoint logarithm.
The reflection test uses all linear combinations of specified insertions,
not the full Osterwalder-Schrader axiom system or a continuum field.
"""
from fractions import Fraction
from mathos.research import rational_cohomology as rc
from mathos.research.finite_spectral_gap import _symmetric
from mathos.research.operator_states import _psd
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _id(n):
    return rc.matrix(n,n,[[int(i==j) for j in range(n)] for i in range(n)])


def _diff(A,B,s=1):
    return rc.matrix(A["rows"],A["cols"],[[x-s*y for x,y in zip(a,b)]
                     for a,b in zip(A["entries"],B["entries"])])


def _power(T,k):
    out=_id(T["rows"])
    while k:
        if k&1:
            out=rc._mul(out,T)
        k//=2
        if k:
            T=rc._mul(T,T)
    return out


def _vector(n,v):
    if type(v) is not list or len(v)!=n:
        raise ValueError("vector dimension mismatch")
    return rc.matrix(n,1,[[rational(x)] for x in v])


def _inner(a,b):
    return rc._mul(rc._transpose(a),b)["entries"][0][0]


def _model(transfer,vacuum,floor,rate,time_step):
    T=_symmetric(transfer)
    n=T["rows"]
    v=_vector(n,vacuum)
    norm=_inner(v,v)
    a,r,h=map(rational,(floor,rate,time_step))
    if n<2 or norm<=0 or not 0<a<=r<1 or h<=0:
        raise ValueError("nontrivial space, vacuum, 0<floor<=rate<1, positive step required")
    if rc._mul(T,v)!=v:
        raise ValueError("vacuum must have eigenvalue one")
    P=rc.matrix(n,n,[[v["entries"][i][0]*v["entries"][j][0]/norm
                     for j in range(n)] for i in range(n)])
    I=_id(n)
    Q=_diff(I,P)
    S=_diff(T,P)
    lower=_psd(_diff(T,I,a))
    upper=_psd(rc.matrix(n,n,[[r*Q["entries"][i][j]-S["entries"][i][j]
                               for j in range(n)] for i in range(n)]))
    return T,v,P,Q,a,r,h,lower,upper


def _record(T,v,P,Q,a,r,h,lower,upper):
    return {"schema":"positive-transfer-gap/v1","transfer":rc._packed(T),
            "vacuum":rc._packed(v),"vacuum_projection":rc._packed(P),
            "spectral_floor":pack(a),"excited_transfer_upper":pack(r),
            "time_step":pack(h),"floor_psd":lower,"excited_upper_psd":upper,
            "hamiltonian":"-log(T)/time_step via finite spectral calculus",
            "vacuum_dimension":1,"hamiltonian_gap_lower":pack((1-r)/h),
            "scope":"finite discrete-time transfer model, not continuum Yang-Mills"}


def gap(transfer,vacuum,floor,rate,time_step):
    return _record(*_model(transfer,vacuum,floor,rate,time_step))


def verify_gap(transfer,vacuum,floor,rate,time_step,c):
    try:
        return _same(c,gap(transfer,vacuum,floor,rate,time_step))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def reflection(transfer,vacuum,floor,rate,time_step,insertions):
    """For insertions [integer time >=0, vector], K_ij =
    <f_i,T^(t_i+t_j) f_j> = <T^t_i f_i,T^t_j f_j>.
    This establishes the finite reflection Gram condition.
    """
    args=_model(transfer,vacuum,floor,rate,time_step)
    T=args[0]
    if type(insertions) is not list:
        raise ValueError("insertion list required")
    xs=[]
    for row in insertions:
        if type(row) is not list or len(row)!=2 or type(row[0]) is not int or row[0]<0:
            raise ValueError("nonnegative integer insertion time required")
        t,f=row[0],_vector(T["rows"],row[1])
        xs.append((t,f,rc._mul(_power(T,t),f)))
    n=len(xs)
    G=rc.matrix(n,n,[[_inner(x,y) for _,_,y in xs] for _,_,x in xs])
    direct=rc.matrix(n,n,[[_inner(f,rc._mul(_power(T,t+s),g))
                           for s,g,_ in xs] for t,f,_ in xs])
    if G!=direct:
        raise ArithmeticError("reflection Gram factorization failed")
    R,pivots,_=rc._reduce(G)
    return {"schema":"finite-reflection-gram/v1","model":_record(*args),
            "insertions":[[t,rc._packed(f)] for t,f,_ in xs],
            "gram":rc._packed(G),"psd":_psd(G),
            "quotient_dimension":len(pivots),"nullspace":rc._packed(rc._kernel(R,pivots))}


def verify_reflection(transfer,vacuum,floor,rate,time_step,insertions,c):
    try:
        return _same(c,reflection(transfer,vacuum,floor,rate,time_step,insertions))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def correlation(transfer,vacuum,floor,rate,time_step,first,second,steps):
    args=_model(transfer,vacuum,floor,rate,time_step)
    T,v,P,Q,a,r,h,_,_=args
    if type(steps) is not int or steps<0:
        raise ValueError("nonnegative integer time required")
    f,g=(_vector(T["rows"],x) for x in (first,second))
    x,y=rc._mul(Q,f),rc._mul(Q,g)
    value=_inner(x,rc._mul(_power(T,steps),y))
    upper=r**(2*steps)*_inner(x,x)*_inner(y,y)
    if value*value>upper:
        raise ArithmeticError("connected correlation bound failed")
    return {"schema":"finite-connected-correlation/v1","model":_record(*args),
            "first":rc._packed(f),"second":rc._packed(g),"steps":steps,
            "correlation":pack(value),"squared_upper":pack(upper)}


def verify_correlation(transfer,vacuum,floor,rate,time_step,first,second,steps,c):
    try:
        return _same(c,correlation(transfer,vacuum,floor,rate,time_step,first,second,steps))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def uniform_family(dimension,rate,time_step):
    """Explicit all-dimension family T=P+r(I-P), P projects onto e0.
    Its excited gap lower is uniform iff (1-r)/h has a uniform lower
    bound. No identification of the increasing carriers is asserted.
    """
    if type(dimension) is not int or dimension<2:
        raise ValueError("dimension at least two required")
    r,h=map(rational,(rate,time_step))
    if not 0<r<1 or h<=0:
        raise ValueError("strict transfer rate and positive step required")
    return {"schema":"explicit-transfer-family/v1","dimension":dimension,
            "vacuum_multiplicity":1,"excited_multiplicity":dimension-1,
            "rate":pack(r),"time_step":pack(h),"gap_lower":pack((1-r)/h),
            "spectrum":"1 on vacuum, rate on orthogonal complement",
            "continuum_reconstruction_certified":False}


def verify_family(dimension,rate,time_step,c):
    try:
        return _same(c,uniform_family(dimension,rate,time_step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
