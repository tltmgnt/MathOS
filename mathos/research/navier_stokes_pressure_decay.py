"""Polynomial pressure decomposition and residual-aware interior energy bounds.

The particular pressure is algebraic, not a whole-space Riesz transform.
All estimates concern represented smooth fields or explicitly assumed
scalar recurrences, never arbitrary weak solutions by residual alone.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_localized as l
from mathos.research import navier_stokes_partial_regularity as pr


def _source(v):
    return l.scale(l.add(*(l.mul(l.derivative(v[j-1],i),
                                l.derivative(v[i-1],j))
                           for i in range(1,4) for j in range(1,4))),-1)


def _integrate_x_twice(p):
    return {(t,x+2,y,z):a/((x+1)*(x+2)) for (t,x,y,z),a in p.items()}


def _particular(source):
    """Right inverse of spatial Laplacian by terminating polynomial series."""
    term=_integrate_x_twice(source)
    result={}
    while term:
        result=l.add(result,term)
        term=l.scale(_integrate_x_twice(l.add(
            l.derivative(l.derivative(term,2),2),
            l.derivative(l.derivative(term,3),3))),-1)
    if l.laplace(result)!=source:
        raise ArithmeticError("Poisson right inverse failed")
    return result


def decompose(velocity,pressure,viscosity):
    nu=rational(viscosity)
    if nu<=0:
        raise ValueError("positive viscosity required")
    v,p=l._velocity(velocity),l.read(pressure)
    source=_source(v)
    particular=_particular(source)
    remainder=l.add(p,l.scale(particular,-1))
    defect=l.laplace(remainder)
    residual=l._residual(v,p,nu)
    if defect!=l.add(*(l.derivative(r,i+1) for i,r in enumerate(residual))):
        raise ArithmeticError("pressure defect identity failed")
    return {"version":"ns-polynomial-pressure-decomposition/v1",
            "velocity":[l.rows(f,True) for f in v],"pressure":l.rows(p,True),
            "viscosity":pack(nu),"poisson_source":l.rows(source,True),
            "particular":l.rows(particular,True),"remainder":l.rows(remainder,True),
            "poisson_defect":l.rows(defect,True),
            "status":"harmonic_remainder" if not defect else "nonharmonic_remainder",
            "scope":"algebraic_particular_not_boundary_value_pressure"}


def verify_decomposition(velocity,pressure,viscosity,c):
    try:
        return c==decompose(velocity,pressure,viscosity)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def _oscillation_bound(f):
    """Sum of absolute coefficients of nonconstant spatial terms on unit box."""
    return sum((abs(a) for (t,x,y,z),a in f.items() if x+y+z),Q(0))


def harmonic_decay(velocity,pressure,viscosity,radius,center,ratio):
    """Uniform spatial oscillation bound for an algebraic harmonic remainder.

    On every nested centered cube of radius rho<=ratio, the pressure
    difference from its spatial cube mean is at most 2*rho*S.
    This uses coefficient bounds, not a harmonic Lp estimate.
    """
    rho=rational(ratio)
    if not 0<rho<=1:
        raise ValueError("ratio in (0,1] required")
    nu,r,c,v,p=pr._normalize(velocity,pressure,viscosity,radius,center)
    a=_particular(_source(v))
    h=l.add(p,l.scale(a,-1))
    if l.laplace(h):
        raise ValueError("normalized harmonic pressure remainder required")
    S=_oscillation_bound(h)
    box=[(-rho*rho,Q(0))]+[(-rho,rho)]*3
    scaled=l.affine(h,[0]*4,[rho*rho,rho,rho,rho])
    q,_=pr._gauge(scaled)
    actual=l.integrate(l.mul(q,q),pr.UNIT_BOX)/8
    upper=4*rho*rho*S*S
    if actual>upper:
        raise ArithmeticError("harmonic oscillation comparison failed")
    return {"version":"ns-harmonic-pressure-decay/v1",
            "normalized_decomposition":decompose([l.rows(f) for f in v],l.rows(p),1),
            "viscosity":pack(nu),"radius":pack(r),"center":[pack(x) for x in c],
            "ratio":pack(rho),"spatial_coefficient_bound":pack(S),
            "mean_squared_oscillation":pack(actual),
            "mean_squared_oscillation_bound":pack(upper),
            "scope":"all_smaller_centered_cubes_coefficient_bound"}


def verify_harmonic_decay(velocity,pressure,viscosity,radius,center,ratio,c):
    try:
        return c==harmonic_decay(velocity,pressure,viscosity,radius,center,ratio)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def interior_energy(velocity,pressure,viscosity,radius,center,bits=64):
    """Residual-aware half-radius Caccioppoli bound in viscosity-one units."""
    q=pr.quantities(velocity,pressure,viscosity,radius,center,bits)
    nu,r,c,v,p=pr._normalize(velocity,pressure,viscosity,radius,center)
    p,_=pr._gauge(p)
    res=l._residual(v,p,Q(1))
    R2=l.integrate(l.add(*(l.mul(f,f) for f in res)),pr.UNIT_BOX)
    I2=unpack(q["velocity_L2_moment"])
    P2=unpack(q["pressure_L2_moment"])
    C=unpack(q["C_upper"])
    pressure_work=pr._root_upper(P2*I2,bits)
    residual_work=pr._root_upper(R2*I2,bits)
    B=13*I2+6*C+12*pressure_work+residual_work
    weight=Q(3,4)**6
    return {"version":"ns-interior-energy-bound/v1","outer":q,
            "residual_L2_moment":pack(R2),"pressure_work_upper":pack(pressure_work),
            "residual_work_upper":pack(residual_work),"weighted_budget":pack(B),
            "inner_ratio":pack(Q(1,2)),"cutoff_lower":pack(weight),
            "inner_A_upper":pack(4*B/weight),"inner_E_upper":pack(2*B/weight),
            "inner_A_plus_E_upper":pack(6*B/weight),
            "scope":"smooth_polynomial_residual_aware"}


def verify_interior_energy(velocity,pressure,viscosity,radius,center,bits,c):
    try:
        return c==interior_energy(velocity,pressure,viscosity,radius,center,bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def iteration(initial_error,contraction,forcing,scale_power,decay_power,levels):
    """Conditional all-level geometric envelope for a scalar excess recurrence.

    E[j+1] <= q E[j] + F a^j, a=2^-decay_power, q<a.
    Radius ratio is 2^-scale_power; exponent alpha=decay_power/(2*scale_power).
    The requested level is symbolic; no enumeration or power allocation.
    """
    M,q,F=map(rational,(initial_error,contraction,forcing))
    if min(M,q,F)<0 or any(type(x) is not int for x in
                          (scale_power,decay_power,levels)):
        raise ValueError("nonnegative errors and integer scale parameters required")
    if not (scale_power>=1 and 1<=decay_power<2*scale_power and levels>=0):
        raise ValueError("require 0<alpha<1 and nonnegative level")
    a=Q(1,1<<decay_power)
    K=M+F/(a-q) if q<a else None
    return {"version":"ns-conditional-excess-iteration/v1","initial_error":pack(M),
            "contraction":pack(q),"forcing":pack(F),"scale_power":scale_power,
            "decay_power":decay_power,"levels":levels,
            "holder_exponent":pack(Q(decay_power,2*scale_power)),
            "envelope_constant":None if K is None else pack(K),
            "radius_dyadic_exponent":scale_power*levels,
            "excess_dyadic_exponent":decay_power*levels,
            "status":"conditional_decay" if K is not None else "inconclusive",
            "unverified_premises":["uniform_excess_recurrence_at_all_claimed_levels",
                                   "campanato_mean_oscillation_and_uniform_center_coverage_for_holder_conclusion"]}


def verify_iteration(initial_error,contraction,forcing,scale_power,decay_power,levels,c):
    try:
        return c==iteration(initial_error,contraction,forcing,scale_power,decay_power,levels)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def polynomial_campanato(velocity,pressure,viscosity,radius,center):
    """Uniform all-center parabolic oscillation bounds on the normalized box.

    For any backward cube cylinder of radius rho<=1 contained in
    the unit box, the oscillation from its own spacetime average
    is bounded pointwise by rho times the reported Lipschitz constant.
    Pressure is first put in the fixed outer cube gauge.
    """
    nu,r,c,v,p=pr._normalize(velocity,pressure,viscosity,radius,center)
    p,_=pr._gauge(p)
    def bound(f):
        # Within the unit box every coordinate has absolute value <=1.
        # Spatial diameter per coordinate <=2*rho, temporal <=rho^2.
        return sum((abs(a)*(t+2*(x+y+z))
                    for (t,x,y,z),a in f.items()),Q(0))
    U=sum(map(bound,v),Q(0))
    P=bound(p)
    return {"version":"ns-polynomial-campanato/v1",
            "velocity":[l.rows(f,True) for f in v],"pressure_gauged":l.rows(p,True),
            "viscosity":pack(nu),"radius":pack(r),"center":[pack(x) for x in c],
            "velocity_oscillation_factor":pack(U),"pressure_oscillation_factor":pack(P),
            "velocity_mean_squared_factor":pack(U*U),
            "pressure_mean_squared_factor":pack(P*P),
            "radius_power":2,"scope":"all_contained_unit_box_cylinders_polynomial_only"}


def verify_polynomial_campanato(velocity,pressure,viscosity,radius,center,c):
    try:
        return c==polynomial_campanato(velocity,pressure,viscosity,radius,center)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
