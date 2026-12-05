"""Residual-aware periodic NS L2 stability and scoped YM energy laws.

The NS estimate compares an actual strong solution (or Leray-Hopf
solution for which relative energy is justified) with a smooth
solenoidal Fourier-time polynomial. It is not an existence proof.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import navier_stokes_engine as ns
from mathos.research import navier_stokes_continuum as local
from mathos.research import navier_stokes_vorticity as vort


def relative_energy(initial,approximation,viscosity,horizon):
    """Squared L2 error y obeys y'+2 nu||grad w||^2 <= A(t)y+||r||^2.

    A(t)=1+2 times a rational Fourier majorant for ||grad v||_infty
    (operator norm bounded by the entrywise sum). The integrated
    residual norm is computed exactly; the exponential multiplier
    is retained as a symbolic dyadic power. Initial mismatch is exact.
    """
    nu,T=map(rational,(viscosity,horizon))
    if nu<=0 or T<=0:
        raise ValueError("positive viscosity and horizon required")
    u0,v=local._initial(initial),local._read(approximation)
    mismatch=dict(u0)
    for (k,j),z in v.items():
        if j==0:
            local._accumulate(mismatch,(k,0),ns._vscale(z,-1))
    I=sum((ns._norm2(z) for z in mismatch.values()),Fraction(0))
    r=local._residual(v,nu)
    R=vort._pair(r,r,T)
    if R<0:
        raise ArithmeticError("negative residual energy")
    L=sum((sum(map(abs,k))*sum(abs(a)+abs(b) for a,b in z)*T**(j+1)/(j+1)
           for (k,j),z in v.items()),Fraction(0))
    A=T+2*L
    # e^A <= 2^ceil(2A). Keep exponent symbolic even for huge bounds.
    exponent=(2*A).__ceil__()
    return {"schema":"ns-relative-energy/v1","initial":local._pack(u0),
            "approximation":local._pack(v),"viscosity":pack(nu),"horizon":pack(T),
            "full_projected_residual":local._pack(r),
            "initial_error_squared":pack(I),"residual_l2_time_squared":pack(R),
            "gradient_sup_time_integral_upper":pack(L),
            "gronwall_exponent":pack(A),"dyadic_exponent":exponent,
            "error_coefficient":pack(I+R),
            "uniform_error_squared_bound":"error_coefficient * 2^dyadic_exponent",
            "integrated_gradient_error_squared_coefficient":pack((I+R)/(2*nu)),
            "integrated_gradient_error_squared_bound":
                "integrated_gradient_error_squared_coefficient * 2^dyadic_exponent",
            "status":"conditional_stability_not_existence"}


def verify_relative(initial,approximation,viscosity,horizon,c):
    try:
        return _same(c,relative_energy(initial,approximation,viscosity,horizon))
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def commuting_yang_mills_energy(n,rank,generator,rows):
    """Exact symbolic energy/dissipation law for existing commuting YM flow.

    E(t)=sum C exp(-r t), ||partial_t A||^2=sum r C exp(-r t).
    Integrating each mode gives C(1-exp(-r t)). No nonlinear interacting
    flow or quantized energy assertion is made.
    """
    from mathos.research import flat_hodge as fh
    flow=fh.abelian_sector_yang_mills(n,rank,generator,rows)
    terms=[]
    initial=Fraction(0)
    for term in flow["energy_terms"]:
        r=term["decay_rate"]
        C=unpack(term["coefficient"])
        if r<=0 or C<0:
            raise ArithmeticError("invalid decay energy")
        initial+=C
        terms.append({"decay_rate":r,"energy_coefficient":pack(C),
                      "dissipation_coefficient":pack(r*C),
                      "integrated_dissipation_coefficient":pack(C)})
    return {"schema":"commuting-ym-energy-law/v1","flow":flow,
            "initial_energy":pack(initial),"terms":terms,
            "identity":"E(t)+integral_0^t ||partial_t A||^2=E(0)",
            "scope":"symbolic commuting-sector exact flow only"}


def verify_yang_mills(n,rank,generator,rows,c):
    try:
        return _same(c,commuting_yang_mills_energy(n,rank,generator,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
