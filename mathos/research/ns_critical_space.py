"""Scale-critical Fourier X^-1 small-data fixed point for periodic NS.

Use mean-zero fields and the complex entrywise l1 coefficient norm.
X^s uses |k|_1^s. The arithmetic certificate invokes the documented
heat semigroup fixed-point theorem, not a Lean proof of the PDE.
"""
from fractions import Fraction
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research.critical_fourier import _l1
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _norm(f,s):
    return sum((Fraction(sum(map(abs,k)))**s*_l1(v) for (k,j),v in f.items()
                if k!=ns._K0),Fraction(0))


def bound(initial_bound,viscosity,radius):
    M,nu,R=map(rational,(initial_bound,viscosity,radius))
    if M<0 or nu<=0 or R<=0:
        raise ValueError("nonnegative initial bound, positive viscosity and radius required")
    K=6/nu
    image=2*M+K*R*R
    q=2*K*R
    return {"schema":"ns-critical-x-minus-one/v1","initial_norm_bound":pack(M),
            "viscosity":pack(nu),"radius":pack(R),"bilinear_constant":pack(K),
            "image_bound":pack(image),"contraction_factor":pack(q),
            "status":"global_critical_mild_solution" if image<=R and q<1 else "inconclusive",
            "space":"Linf X^-1 + (nu/3) L1 X^1, mean-zero periodic solenoidal fields"}


def verify_bound(initial_bound,viscosity,radius,c):
    try:
        return _same(c,bound(initial_bound,viscosity,radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def small_data(rows,viscosity,radius):
    f=local._initial(rows)
    if (ns._K0,0) in f:
        raise ValueError("mean-zero initial data required")
    return {"schema":"ns-critical-fourier-data/v1","initial":local._pack(f),
            "bound":bound(_norm(f,-1),viscosity,radius)}


def verify_small_data(rows,viscosity,radius,c):
    try:
        return _same(c,small_data(rows,viscosity,radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def product(first,second):
    a,b=local._initial(first),local._initial(second)
    if (ns._K0,0) in a or (ns._K0,0) in b:
        raise ValueError("mean-zero fields required")
    B=local._bilinear(a,b)
    if (ns._K0,0) in B:
        raise ArithmeticError("nonzero mean of divergence")
    A0,B0=_norm(a,0),_norm(b,0)
    norm=_norm(B,-1)
    if norm>4*A0*B0:
        raise ArithmeticError("critical product bound failed")
    for f in (a,b):
        if _norm(f,0)**2>_norm(f,-1)*_norm(f,1):
            raise ArithmeticError("critical interpolation failed")
    return {"schema":"ns-critical-product/v1","first":local._pack(a),"second":local._pack(b),
            "nonlinearity":local._pack(B),"x_minus_one":pack(norm),
            "product_upper":pack(4*A0*B0),
            "first_norms":[pack(_norm(a,s)) for s in (-1,0,1)],
            "second_norms":[pack(_norm(b,s)) for s in (-1,0,1)]}


def verify_product(first,second,c):
    try:
        return _same(c,product(first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
