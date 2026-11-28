"""Exact cube majorants for classical interior epsilon-regularity quantities.

The inscribed ball cylinder is bounded by its containing cube. A numeric
threshold is a caller premise, never an internally established universal
epsilon. Nonzero polynomial residuals do not establish suitable solutions.
"""
from fractions import Fraction as Q
from math import isqrt
from mathos.research.analytic_intervals import rational,pack,unpack
from mathos.research import navier_stokes_localized as l

UNIT_BOX=[(-Q(1),Q(0))]+[(-Q(1),Q(1))]*3


def _root_upper(x,bits):
    """Least dyadic at the requested precision not below sqrt(x)."""
    if x<0 or type(bits) is not int or bits<1:
        raise ValueError("nonnegative radicand and positive precision required")
    scale=1<<bits
    y=x*scale*scale
    n=isqrt(y.numerator//y.denominator)
    if n*n<y:
        n+=1
    return Q(n,scale)


def _normalize(velocity,pressure,viscosity,radius,center):
    nu,r=map(rational,(viscosity,radius))
    if nu<=0 or r<=0 or type(center) is not list or len(center)!=4:
        raise ValueError("positive viscosity, radius and four rational coordinates required")
    c=list(map(rational,center))
    scales=[r*r/nu,r,r,r]
    v=[l.scale(l.affine(u,c,scales),r/nu) for u in l._velocity(velocity)]
    p=l.scale(l.affine(l.read(pressure),c,scales),(r/nu)**2)
    return nu,r,c,v,p


def _gauge(p):
    """Subtract the spatial cube mean at each time (unit cube volume 8)."""
    mean={}
    for (t,x,y,z),a in p.items():
        if x%2 or y%2 or z%2:
            continue
        k=(t,0,0,0)
        mean[k]=mean.get(k,Q(0))+a/((x+1)*(y+1)*(z+1))
    return l.add(p,l.scale(mean,-1)),mean


def _time_energy(v):
    # Integral of squared velocity over the cube, polynomial in time.
    out={}
    for (t,x,y,z),a in l.scale(l._energy(v),2).items():
        if x%2 or y%2 or z%2:
            continue
        out[t]=out.get(t,Q(0))+8*a/((x+1)*(y+1)*(z+1))
    return {t:a for t,a in out.items() if a}


def quantities(velocity,pressure,viscosity,radius,center,bits=64):
    """Bound normalized A, E, C, D on the inscribed ball cylinder.

    Normalize to viscosity one, unit radius and time interval [-1,0].
    C is integral |u|^3 and D is integral |p-g(t)|^(3/2), where g
    is the cube spatial average. The uncentered pressure criterion
    applies after this time-dependent gauge change.
    """
    if type(bits) is not int or bits<1:
        raise ValueError("positive dyadic precision required")
    nu,r,c,v,p=_normalize(velocity,pressure,viscosity,radius,center)
    q,mean=_gauge(p)
    s=l.scale(l._energy(v),2)
    I2=l.integrate(s,UNIT_BOX)
    I4=l.integrate(l.mul(s,s),UNIT_BOX)
    P2=l.integrate(l.mul(q,q),UNIT_BOX)
    E=l.integrate(l._diss(v),UNIT_BOX)
    A=sum(map(abs,_time_energy(v).values()),Q(0))
    C2=I2*I4
    D4=8*P2**3
    C=_root_upper(C2,bits)
    D=_root_upper(_root_upper(D4,2*bits),bits)
    residual=l._residual(v,q,Q(1))
    return {"version":"ns-ckn-cube-majorants/v1","velocity":[l.rows(f,True) for f in l._velocity(velocity)],
            "pressure":l.rows(l.read(pressure),True),"viscosity":pack(nu),"radius":pack(r),
            "center":[pack(x) for x in c],"bits":bits,
            "unit_pressure_gauge":l.rows(mean,True),
            "normalized_residual":[l.rows(f,True) for f in residual],
            "solution_scope":"exact_smooth_polynomial" if not any(residual) else "polynomial_candidate_only",
            "velocity_L2_moment":pack(I2),"velocity_L4_moment":pack(I4),
            "pressure_L2_moment":pack(P2),"A_upper":pack(A),"E_upper":pack(E),
            "C_squared_majorant":pack(C2),"D_fourth_majorant":pack(D4),
            "C_upper":pack(C),"D_upper":pack(D),"combined_upper":pack(C+D)}


def verify_quantities(velocity,pressure,viscosity,radius,center,bits,c):
    try:
        return c==quantities(velocity,pressure,viscosity,radius,center,bits)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def threshold(velocity,pressure,viscosity,radius,center,epsilon,*,bits=64,
              velocity_error_c=None,pressure_error_d=None):
    """Compare with a supplied threshold, optionally for a nearby unknown path.

    Error inputs are assumed dimensionless integrals on the inscribed
    normalized ball cylinder, not verified residual-to-solution estimates.
    Pressure error must use a compatible time-dependent gauge.
    """
    eps=rational(epsilon)
    if eps<=0:
        raise ValueError("positive supplied threshold required")
    q=quantities(velocity,pressure,viscosity,radius,center,bits)
    C,D=unpack(q["C_upper"]),unpack(q["D_upper"])
    premises=["supplied_epsilon_is_valid_for_viscosity_one_ball_criterion"]
    if velocity_error_c is None and pressure_error_d is None:
        errors=None
        if q["solution_scope"]!="exact_smooth_polynomial":
            premises.append("candidate_is_a_suitable_weak_solution")
    else:
        if velocity_error_c is None or pressure_error_d is None:
            raise ValueError("both comparison error bounds required")
        e,f=map(rational,(velocity_error_c,pressure_error_d))
        if min(e,f)<0:
            raise ValueError("nonnegative comparison errors required")
        errors={"velocity_L3_integral":pack(e),"pressure_L3half_integral":pack(f)}
        C=4*(C+e)
        D=2*(D+f)
        premises.extend(["target_is_a_suitable_weak_solution",
                         "normalized_comparison_integral_bounds_with_compatible_pressure_gauge"])
    status="inconclusive"
    if C+D<eps:
        status=("candidate_only_threshold_met" if errors is None and
                q["solution_scope"]=="polynomial_candidate_only" else "conditional_threshold_met")
    return {"version":"ns-epsilon-conditional/v1","quantities":q,"epsilon":pack(eps),
            "comparison_errors":errors,"C_upper":pack(C),"D_upper":pack(D),
            "combined_upper":pack(C+D),"unverified_premises":premises,
            "status":status}


def verify_threshold(velocity,pressure,viscosity,radius,center,epsilon,c,*,bits=64,
                     velocity_error_c=None,pressure_error_d=None):
    try:
        return c==threshold(velocity,pressure,viscosity,radius,center,epsilon,bits=bits,
                           velocity_error_c=velocity_error_c,pressure_error_d=pressure_error_d)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False


def budget(total_dissipation,viscosity,radius,epsilon):
    """Conditional count bound for disjoint equal-scale cylinders.

    Assumes the total bounds their summed physical unweighted integral
    of |grad u|^2 and every selected cylinder carries >= epsilon*nu*r.
    """
    E,nu,r,e=map(rational,(total_dissipation,viscosity,radius,epsilon))
    if E<0 or min(nu,r,e)<=0:
        raise ValueError("nonnegative budget and positive parameters required")
    cost=e*nu*r
    return {"version":"ns-dissipation-count/v1","total_dissipation":pack(E),
            "viscosity":pack(nu),"radius":pack(r),"epsilon":pack(e),
            "minimum_cell_dissipation":pack(cost),"maximum_disjoint_count":E//cost,
            "scope":"conditional_equal_scale_count_not_singular_set_dimension"}


def verify_budget(total_dissipation,viscosity,radius,epsilon,c):
    try:
        return c==budget(total_dissipation,viscosity,radius,epsilon)
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def dissipation_cover(velocity,viscosity,radius,centers,epsilon):
    """Exact mass accounting for a supplied disjoint finite family of cubes."""
    nu,r,e=map(rational,(viscosity,radius,epsilon))
    if min(nu,r,e)<=0 or type(centers) is not list:
        raise ValueError("positive parameters and center list required")
    v=l._velocity(velocity)
    boxes=[]
    for c in centers:
        if type(c) is not list or len(c)!=4:
            raise ValueError("four rational center coordinates required")
        t,x,y,z=map(rational,c)
        box=[(t-r*r/nu,t)]+[(a-r,a+r) for a in (x,y,z)]
        if any(all(max(a,c)<min(b,d) for (a,b),(c,d) in zip(box,old)) for old in boxes):
            raise ValueError("positive-volume overlap")
        boxes.append(box)
    diss=l._diss(v)
    masses=[l.integrate(diss,box) for box in boxes]
    total=sum(masses,Q(0))
    count=sum(x>=e*nu*r for x in masses)
    w=budget(total,nu,r,e)
    if count>w["maximum_disjoint_count"]:
        raise ArithmeticError("count bound violated")
    return {"version":"ns-polynomial-dissipation-cover/v1",
            "velocity":[l.rows(f,True) for f in v],
            "centers":[[pack(x) for x in map(rational,c)] for c in centers],
            "physical_dissipation_masses":[pack(x) for x in masses],
            "threshold_count":count,"budget":w,"scope":"finite_polynomial_cells_only"}


def verify_cover(velocity,viscosity,radius,centers,epsilon,c):
    try:
        return c==dissipation_cover(velocity,viscosity,radius,centers,epsilon)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return False
