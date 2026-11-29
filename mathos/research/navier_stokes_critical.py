"""Scale-critical Fourier estimates for unforced mean-zero periodic 3D NS.

All numerical witnesses are exact rationals. Global conclusions use the
Galerkin a priori and compactness argument in docs/portfolio/NS_CRITICAL.md;
the Python checker is not a formal refinement of that argument.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_continuation as cont


def _mean_zero(f):
    if any(k==ns._K0 for k,j in f):
        raise ValueError("mean-zero Fourier data required")
    return f


def _homogeneous(f,order,T=1):
    """Use |k|_1 as frequency and the component complex l1 norm."""
    return sum((Fraction(sum(map(abs,k)))**order*T**j*
                sum(abs(a)+abs(b) for a,b in v)
                for (k,j),v in f.items()),Fraction(0))


def norms(initial,orders):
    f=_mean_zero(local._initial(initial))
    if type(orders) is not list or any(type(s) is not int for s in orders):
        raise ValueError("integer orders required")
    return {"version":"ns-homogeneous-norms/v1","initial":local._pack(f),
            "orders":orders[:],"norms":[pack(_homogeneous(f,s)) for s in orders]}


def verify_norms(initial,orders,c):
    try:
        return c==norms(initial,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def dilate(initial,factor):
    """Integer spatial covering and critical velocity rescaling on the torus."""
    if type(factor) is not int or factor<1:
        raise ValueError("positive integer dilation required")
    f=_mean_zero(local._initial(initial))
    return cont._rows({(tuple(factor*x for x in k),0):ns._vscale(v,factor)
                      for (k,j),v in f.items()})


def scaling(initial,factor,orders):
    a=norms(initial,orders)
    b=norms(dilate(initial,factor),orders)
    expected=[pack(unpack(x)*Fraction(factor)**(s+1))
              for x,s in zip(a["norms"],orders)]
    if b["norms"]!=expected:
        raise ArithmeticError("homogeneous scaling identity failed")
    return {"version":"ns-critical-scaling/v1","factor":factor,
            "original":a,"dilated":b}


def verify_scaling(initial,factor,orders,c):
    try:
        return c==scaling(initial,factor,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _criterion(M,nu):
    delta=nu/3-3*M
    ok=delta>0
    return {"initial_critical_norm":pack(M),"critical_threshold":pack(nu/9),
            "dissipation_margin":pack(delta),
            "integrated_X1_bound":pack(M/delta) if ok else None,
            "integrated_X0_squared_bound":pack(M*M/delta) if ok else None,
            "status":"critical_small_data" if ok else "inconclusive"}


def certify(initial,viscosity,orders=None):
    """Uniform-in-cutoff critical and higher-order Galerkin bounds.

    X^-1 smallness is scale invariant. Under the strict margin,
    all requested nonnegative orders have symbolic exponential bounds.
    No huge exponential need be materialized.
    """
    f=_mean_zero(local._initial(initial))
    nu=rational(viscosity)
    if nu<=0:
        raise ValueError("positive viscosity required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer higher orders required")
    M=_homogeneous(f,-1)
    c=_criterion(M,nu)
    higher=[]
    if c["status"]=="critical_small_data":
        J=unpack(c["integrated_X0_squared_bound"])
        for s in orders:
            C=3*2**(s+1)
            exponent=3*C*C*J/(2*nu)
            # exp(exponent) <= 2^ceil(2*exponent). Store the exponent,
            # not the potentially astronomical integer power.
            bits=(2*exponent).__ceil__()
            higher.append({"order":s,"initial_norm":pack(_homogeneous(f,s)),
                           "nonlinear_constant":C,
                           "gronwall_exponent":pack(exponent),
                           "dyadic_growth_exponent":bits})
    return {"version":"ns-critical-small-data/v1","initial":local._pack(f),
            "viscosity":pack(nu),"orders":orders[:],"criterion":c,
            "higher_order_bounds":higher}


def verify(initial,viscosity,orders,c):
    try:
        return c==certify(initial,viscosity,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def continuation_integrals(initial,viscosity,order,steps,certificate):
    """Upper bounds on finite-interval Serrin and vorticity integrals.

    A replayed prefix is sufficient; failed slabs never contribute.
    For the vorticity bound require order >= 1. These are bounds on
    certified paths, not a blowup detector or a general regularity oracle.
    """
    if not cont.verify_chain(initial,viscosity,order,steps,certificate):
        raise ValueError("invalid continuation certificate")
    duration=unpack(certificate["covered_until"])
    serrin=vorticity=Fraction(0)
    for step in certificate["steps"]:
        c=step["certificate"]
        if c["status"]!="certified_slab":
            break
        T=unpack(step["end"])-unpack(step["start"])
        U=unpack(c["uniform_norm_bound"])
        serrin+=T*U*U
        if order>=1:
            vorticity+=T*U
    return {"version":"ns-continuation-integrals/v1","chain":certificate,
            "covered_until":pack(duration),"velocity_L2t_Linfx_squared_bound":pack(serrin),
            "vorticity_L1t_Linfx_bound":pack(vorticity) if order>=1 else None}


def verify_continuation_integrals(initial,viscosity,order,steps,certificate,c):
    try:
        return c==continuation_integrals(initial,viscosity,order,steps,certificate)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def instantaneous(initial,viscosity):
    """Check the actual full projected nonlinear term against its critical majorant.

    This is a single-field diagnostic, not evidence that an arbitrary
    trajectory maintains the smallness condition.
    """
    f=_mean_zero(local._initial(initial))
    nu=rational(viscosity)
    if nu<=0:
        raise ValueError("positive viscosity required")
    b=local._bilinear(f,f)
    a,z,p=(_homogeneous(f,s) for s in (-1,0,1))
    N=_homogeneous(b,-1)
    D=sum((Fraction(ns._norm(k),sum(map(abs,k)))*
           sum(abs(x)+abs(y) for x,y in v) for (k,j),v in f.items()),Fraction(0))
    if not (N<=3*z*z<=3*a*p and nu*D>=nu*p/3):
        raise ArithmeticError("critical majorant failed")
    return {"version":"ns-critical-instantaneous/v1","initial":local._pack(f),
            "viscosity":pack(nu),"nonlinear":local._pack(b),
            "critical_nonlinear_norm":pack(N),"Xminus1":pack(a),
            "X0":pack(z),"X1":pack(p),"diffusive_term":pack(nu*D),
            "critical_upper_derivative":pack(N-nu*D)}


def verify_instantaneous(initial,viscosity,c):
    try:
        return c==instantaneous(initial,viscosity)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
