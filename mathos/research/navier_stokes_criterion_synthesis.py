"""Counterexample-guided exact synthesis of a sharper critical NS criterion.

Universal scalar symbol inequalities are decided algebraically, not by
frequency sampling. The PDE implication uses the documented critical
Galerkin argument. Obstructions concern this inequality template only.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_critical as critical


def _column(k,i=0):
    d=ns._norm(k)
    return Q(d-k[i]**2+abs(k[i])*sum(abs(x) for j,x in enumerate(k) if j!=i),d)


def symbol_constant(constant):
    """Decide ||P_k||_1 <= C for every nonzero integer k.

    C>=0. The exact obstruction uses an integer Fourier mode, with
    a coordinate basis vector as input (not a claimed fluid solution).
    """
    C=rational(constant)
    if C<0:
        raise ValueError("nonnegative candidate required")
    margin=2*C*(C-1)-1
    ok=C>0 and margin>=0
    witness=None
    if not ok:
        k=(C.denominator,C.numerator,C.numerator) if C>0 else (0,1,0)
        actual=_column(k)
        if actual<=C:
            raise ArithmeticError("invalid column counterexample")
        witness={"frequency":list(k),"column":0,"column_norm":pack(actual),
                 "violation":pack(actual-C)}
    return {"version":"ns-leray-constant/v1","constant":pack(C),
            "sos_margin":pack(margin),"counterexample":witness,
            "status":"universal_symbol_bound" if ok else "refuted_symbol_bound"}


def verify_symbol(constant,c):
    try:
        return c==symbol_constant(constant)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def diffusion_constant(constant):
    """Decide |k|_2^2 >= d |k|_1^2 for every nonzero integer k."""
    d=rational(constant)
    if d<0:
        raise ValueError("nonnegative diffusion coefficient required")
    return {"version":"ns-diffusion-constant/v1","constant":pack(d),
            "margin":pack(Q(1,3)-d),
            "counterexample":None if d<=Q(1,3) else
                {"frequency":[1,1,1],"ratio":pack(Q(1,3)),"violation":pack(d-Q(1,3))},
            "status":"universal_diffusion_bound" if d<=Q(1,3) else "refuted_diffusion_bound"}


def verify_diffusion(constant,c):
    try:
        return c==diffusion_constant(constant)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def refine():
    """Lazy exact brackets for the sharp universal column norm.

    The lower endpoint has an explicit counterexample; the upper endpoint
    has a universal sum-of-squares proof. No fixed refinement limit.
    """
    lo,hi=Q(1),Q(3,2)
    while True:
        yield {"lower":symbol_constant(lo),"upper":symbol_constant(hi),
               "width":pack(hi-lo)}
        mid=(lo+hi)/2
        if symbol_constant(mid)["status"]=="universal_symbol_bound":
            hi=mid
        else:
            lo=mid


def criterion(initial,viscosity,constant,diffusion="1/3",orders=None):
    f=critical._mean_zero(local._initial(initial))
    nu,C,d=map(rational,(viscosity,constant,diffusion))
    if nu<=0:
        raise ValueError("positive viscosity required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer orders required")
    symbol=symbol_constant(C)
    dissip=diffusion_constant(d)
    M=critical._homogeneous(f,-1)
    delta=nu*d-C*M
    valid=(symbol["status"]=="universal_symbol_bound" and
           dissip["status"]=="universal_diffusion_bound")
    success=valid and delta>0
    J=M*M/delta if success else None
    higher=[]
    if success:
        # Retain the existing conservative higher-order constants, using
        # the optimal diffusion 1/3 independently of the selected d.
        for s in orders:
            A=3*2**(s+1)
            G=3*A*A*J/(2*nu)
            higher.append({"order":s,"initial_norm":pack(critical._homogeneous(f,s)),
                           "gronwall_exponent":pack(G),"dyadic_growth_exponent":(2*G).__ceil__()})
    return {"version":"ns-synthesized-critical/v1","initial":local._pack(f),
            "viscosity":pack(nu),"orders":orders[:],"symbol":symbol,"diffusion":dissip,
            "initial_critical":pack(M),"margin":pack(delta),
            "integrated_X1_bound":pack(M/delta) if success else None,
            "integrated_X0_squared_bound":pack(J) if success else None,
            "higher_order_bounds":higher,
            "dependencies":[
                {"id":"column_sos","kind":"universal_algebra","requires":[]},
                {"id":"diffusion_sos","kind":"universal_algebra","requires":[]},
                {"id":"critical_absorption","kind":"documented_fourier_differential_inequality",
                 "requires":["column_sos","diffusion_sos"]},
                {"id":"global_smooth_limit","kind":"documented_analytic_argument_not_kernel_refined",
                 "requires":["critical_absorption"]}],
            "status":"critical_small_data" if success else
                "refuted_inequality_template" if not valid else "inconclusive"}


def verify_criterion(initial,viscosity,constant,diffusion,orders,c):
    try:
        return c==criterion(initial,viscosity,constant,diffusion,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def synthesize(initial,viscosity,orders=None):
    """Find a strict rational margin or prove this template cannot supply one.

    For M>0 the necessary target C<nu/(3M) is tested exactly.
    The optimal real column constant is irrational, so a rational
    target never equals it. If feasible, bisection terminates.
    """
    f=critical._mean_zero(local._initial(initial))
    nu=rational(viscosity)
    if nu<=0:
        raise ValueError("positive viscosity required")
    orders=[0,1,2] if orders is None else orders
    if type(orders) is not list or any(type(s) is not int or s<0 for s in orders):
        raise ValueError("nonnegative integer orders required")
    M=critical._homogeneous(f,-1)
    target=nu/(3*M) if M else None
    obstruction=None
    trace=[]
    proof=None
    if target is not None:
        test=symbol_constant(target)
        if test["status"]=="refuted_symbol_bound":
            obstruction={"reason":"strict_target_below_universal_column_constant",
                         "target_test":test,
                         "scope":"this_separable_symbol_diffusion_template_only"}
    if obstruction is None:
        for bracket in refine():
            trace.append(bracket)
            C=unpack(bracket["upper"]["constant"])
            if target is None or C<target:
                proof=criterion(initial,nu,C,Q(1,3),orders)
                if proof["status"]!="critical_small_data":
                    raise ArithmeticError("synthesized margin failed")
                break
    return {"version":"ns-critical-criterion-synthesis/v1","initial":local._pack(f),
            "viscosity":pack(nu),"orders":orders[:],"initial_critical":pack(M),
            "strict_constant_target":None if target is None else pack(target),
            "trace":trace,"criterion":proof,"obstruction":obstruction,
            "status":"sufficient_criterion_found" if proof else "template_obstructed",
            "unresolved":[] if proof else ["find_different_regularization_or_regularity_argument"],
            "assurance":"exact_algebra_and_documented_analytic_dependencies"}


def verify_synthesis(initial,viscosity,orders,c):
    try:
        return c==synthesize(initial,viscosity,orders)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
