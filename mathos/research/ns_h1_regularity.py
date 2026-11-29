"""Periodic 3D Navier-Stokes H1 small-data and conditional continuation.

Normalized Haar measure on the 2*pi torus, unforced, viscosity >0.
The small-data criterion is independent of the previous Wiener norm
criterion. Classical local H1 strong existence and continuation are
explicit mathematical dependencies, not new Lean refinements.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local


def _positive(x):
    x=rational(x)
    if x<=0:
        raise ValueError("positive parameter required")
    return x


def h1_bound(energy,viscosity):
    """Given mean-zero divergence-free H1 data with ||grad u0||^2<=E,
    the criterion 64 E < nu^2 implies global strong continuation.

    For smooth mean-zero fields, ||u||_infty <= 8||Delta u||_2:
    sum_{k!=0}|k|^-4 <= sum_{m>=1}(24m^2+2)/m^4 <=52<64.
    The enstrophy inequality then absorbs convection.
    """
    E,nu=rational(energy),_positive(viscosity)
    if E<0:
        raise ValueError("nonnegative squared gradient bound required")
    ok=64*E<nu*nu
    # Use rational upper bound on 8 sqrt(E): (nu^2+64E)/(2nu).
    convection=(nu*nu+64*E)/(2*nu)
    gap=nu-convection
    return {"schema":"ns-h1-small-data-bound/v1","gradient_squared_bound":pack(E),
            "viscosity":pack(nu),"lattice_sum_upper":52,"linfty_laplacian_constant":8,
            "convection_upper":pack(convection),"absorption_gap":pack(gap) if ok else None,
            "enstrophy_decay_rate":pack(2*gap) if ok else None,
            "integrated_laplacian_squared_bound":pack(E/(2*gap)) if ok else None,
            "status":"global_h1_strong_solution" if ok else "inconclusive",
            "hypotheses":"mean-zero solenoidal H1 data on the periodic 3D torus"}


def verify_h1_bound(energy,viscosity,c):
    try:
        return _same(c,h1_bound(energy,viscosity))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def small_data(initial,viscosity):
    f=local._initial(initial)
    if (ns._K0,0) in f:
        raise ValueError("mean-zero initial data required")
    E=sum((ns._norm(k)*ns._norm2(v) for (k,j),v in f.items()),Fraction(0))
    return {"schema":"ns-h1-fourier-small-data/v1","initial":local._pack(f),
            "bound":h1_bound(E,viscosity)}


def verify_small_data(initial,viscosity,c):
    try:
        return _same(c,small_data(initial,viscosity))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _exp_dyadic(x):
    """exp(x)<=2^ceil(2x) for x>=0; retain symbolic exponent."""
    return (2*x).__ceil__()


def conditional_serrin(initial_gradient_squared,viscosity,integrated_velocity_sup_squared):
    """Conditional endpoint Serrin criterion (L2_t L-infinity_x).

    For a smooth solution up to T, the supplied integral bound on
    ||u||_infty^2 implies ||grad u(t)||^2<=E exp(M/nu).
    Standard H1 continuation then applies; the integral is NOT
    established by this arithmetic certificate.
    """
    E,M=map(rational,(initial_gradient_squared,integrated_velocity_sup_squared))
    nu=_positive(viscosity)
    if min(E,M)<0:
        raise ValueError("nonnegative energy and integral bound required")
    return {"schema":"ns-conditional-serrin/v1","initial_gradient_squared":pack(E),
            "viscosity":pack(nu),"velocity_sup_squared_integral_bound":pack(M),
            "exponent":pack(M/nu),"dyadic_exponent":_exp_dyadic(M/nu),
            "gradient_squared_bound":"initial_gradient_squared * 2^dyadic_exponent",
            "status":"conditional_continuation_only",
            "actual_solution_integral_verified":False}


def verify_serrin(initial_gradient_squared,viscosity,integrated_velocity_sup_squared,c):
    try:
        return _same(c,conditional_serrin(initial_gradient_squared,viscosity,integrated_velocity_sup_squared))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def interpolate(rows,lower,upper,middle):
    """Exact squared Fourier Sobolev log-convexity (integer orders).

    For a real finite Fourier field, E_m^(b-a)<=
    E_a^(b-m) E_b^(m-a), with weights 1+|k|^2. This is Holder
    on the coefficient measure; no interpolation constant inferred.
    """
    if any(type(s) is not int or s<0 for s in (lower,upper,middle)) or not lower<middle<upper:
        raise ValueError("strictly intermediate nonnegative integer order required")
    f=local._initial(rows)
    def energy(s):
        return sum(((1+ns._norm(k))**s*ns._norm2(v) for (k,j),v in f.items()),Fraction(0))
    a,m,b=map(energy,(lower,middle,upper))
    lhs=m**(upper-lower)
    rhs=a**(upper-middle)*b**(middle-lower)
    if lhs>rhs:
        raise ArithmeticError("interpolation failed")
    return {"schema":"ns-fourier-interpolation/v1","field":local._pack(f),
            "orders":[lower,middle,upper],"energies":list(map(pack,(a,m,b))),
            "lhs":pack(lhs),"rhs":pack(rhs)}


def verify_interpolation(rows,lower,upper,middle,c):
    try:
        return _same(c,interpolate(rows,lower,upper,middle))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
