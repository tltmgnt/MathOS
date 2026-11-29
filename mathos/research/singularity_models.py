"""Exact blow-up diagnostics for explicit geometric models.

Ricci: product round sphere/flat torus scaling, as in geometric_flow.
Gauge: compactly supported C^1 additive/commuting-sector connection
on R^d, not a Yang-Mills solution. Its curvature energy illustrates
critical dimension four and concentration of measures.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import geometric_flow as gf


def ricci_rescaling(factors,time):
    flow=gf.ricci_flow(factors,time)
    if flow["first_extinction"] is None:
        raise ValueError("no finite extinction in this model")
    t=rational(time)
    end=unpack(flow["first_extinction"])
    tau=end-t
    data=[]
    curvature2=Fraction(0)
    typeI=Fraction(0)
    for kind,n,c,lam in gf._read(factors):
        s=c-2*lam*t
        critical=bool(lam and c/(2*lam)==end)
        K=1/s if lam else Fraction(0)
        curvature2+=2*n*(n-1)*K*K if lam else 0
        if lam:
            typeI+=Fraction(n*(n-1),2*lam*lam)
        data.append({"kind":kind,"dimension":n,"rescaled_scale":pack(s/tau),
                     "rescaled_sectional":pack(tau*K),
                     "shrinks_at_first_extinction":critical,
                     "limiting_sectional":pack(Fraction(1,2*lam) if critical else 0)})
    if tau*tau*curvature2>typeI:
        raise ArithmeticError("Type I bound failed")
    return {"schema":"product-ricci-type-I/v1","flow":flow,"remaining_time":pack(tau),
            "rescaled_factors":data,"curvature_norm_squared":pack(curvature2),
            "scaled_curvature_norm_squared":pack(tau*tau*curvature2),
            "type_I_squared_constant":pack(typeI),
            "scope":"explicit product metrics; no general singularity classification"}


def verify_ricci(factors,time,c):
    try:
        return _same(c,ricci_rescaling(factors,time))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _integral_square(coeffs,a=Fraction(-1),b=Fraction(1)):
    return sum((x*y*(b**(i+j+1)-a**(i+j+1))/(i+j+1)
                for i,x in enumerate(coeffs) for j,y in enumerate(coeffs)),Fraction(0))


def gauge_concentration(d,scale,lip):
    """A_lambda=lambda^-1 prod_j f(x_j/lambda) dx_1, f=(1-x^2)^2
    on [-1,1], zero outside. Curvature F=dA. Energy convention
    integral |F|^2 (no factor 1/2), scalar generator of norm one.
    For d=4 and any l-infinity Lipschitz test of constant lip,
    error against a Dirac mass of the same energy <= lip*lambda*E.
    """
    if type(d) is not int or d<2:
        raise ValueError("dimension at least two required")
    s,L=map(rational,(scale,lip))
    if s<=0 or L<0:
        raise ValueError("positive scale and nonnegative Lipschitz bound required")
    f=[1,0,-2,0,1]
    df=[0,-4,0,4]
    norm=_integral_square(f)
    deriv=_integral_square(df)
    E=(d-1)*deriv*norm**(d-1)
    energy=E*s**(d-4)
    return {"schema":"scaled-gauge-curvature-energy/v1","dimension":d,
            "scale":pack(s),"lip_bound":pack(L),
            "base_bump_squared_integral":pack(norm),"base_derivative_squared_integral":pack(deriv),
            "base_energy":pack(E),"energy":pack(energy),
            "support_linf_radius":pack(s),"scaling_exponent":d-4,
            "same_mass_dirac_test_error":pack(L*s*energy),
            "critical_fixed_mass":d==4,
            "scope":"C1 compactly supported commuting connection; not a PDE solution"}


def verify_gauge(d,scale,lip,c):
    try:
        return _same(c,gauge_concentration(d,scale,lip))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def critical_modulus(epsilon,lip):
    """A scale strictly small enough for bounded Lipschitz test error < epsilon."""
    e,L=map(rational,(epsilon,lip))
    if e<=0 or L<0:
        raise ValueError("positive tolerance and nonnegative Lipschitz bound required")
    E=unpack(gauge_concentration(4,1,L)["base_energy"])
    s=min(Fraction(1),e/(2*L*E)) if L else Fraction(1)
    w=gauge_concentration(4,s,L)
    if unpack(w["same_mass_dirac_test_error"])>=e:
        raise ArithmeticError("concentration modulus failed")
    return {"schema":"critical-gauge-concentration-modulus/v1","epsilon":pack(e),
            "max_scale":pack(s),"witness":w}


def verify_modulus(epsilon,lip,c):
    try:
        return _same(c,critical_modulus(epsilon,lip))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
