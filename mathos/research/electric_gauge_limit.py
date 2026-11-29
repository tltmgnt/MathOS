"""Controlled continuous-time electric Z2 limit, fixed spatial cube.

Independent link flips with rate m/2 descend to gauge orbits.
No spatial continuum limit, non-Abelian measure or relativistic
Osterwalder-Schrader construction is inferred.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.lattice_gauge_transfer import _geometry
from mathos.research.polynomial_forms import _same


def electric_limit(mass_parameter,step,steps,bits=48):
    m,a=map(rational,(mass_parameter,step))
    x=m*a
    if m<=0 or a<=0 or not 0<x<1:
        raise ValueError("positive rate and step with m*a<1 required")
    if type(steps) is not int or not 0<=steps<=1024 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("steps 0..1024 and precision 24..128 required")
    C,_,E,_,_=_geometry()
    g=Grid(bits)
    t=a*steps
    r=1-x
    lengths=[c.bit_count() for c in C]
    least=min(k for k in lengths if k)
    discrete=[r**(steps*k) for k in lengths]
    continuum=[g.exp(g.box(-m*t*k)) for k in lengths]
    # 0<=exp(-x)-(1-x)<=x^2/2. Telescoping powers gives
    # error <= n*k*x^2/2, uniform in each fixed time window.
    errors=[min(Q(1),steps*k*x*x/2) for k in lengths]
    for d,(lo,hi),e in zip(discrete,continuum,errors):
        if hi<d or lo>d+e:
            raise ArithmeticError("electric spectral limit inconsistent")
    # Independent Bernoulli link flip laws differ in TV by at most
    # x^2/4 per link; coupling and pushforward give a cylinder bound.
    tv=min(Q(1),len(E)*steps*x*x/4)
    return {"schema":"fixed-cube-electric-time-limit/v1","mass_parameter":pack(m),
            "step":pack(a),"steps":steps,"time":pack(t),"temporal_rate":pack(r),
            "cycle_lengths":lengths,"discrete_transfer_eigenvalues":list(map(pack,discrete)),
            "continuum_eigenvalue_intervals":[list(map(pack,b)) for b in continuum],
            "spectral_error_bounds":list(map(pack,errors)),
            "sampled_path_total_variation_upper":pack(tv),
            "one_step_jump_probability_upper":pack(min(Q(1),len(E)*x/2)),
            "expected_jump_count_upper":pack(len(E)*m*t/2),
            "continuous_time_gap":pack(m*least),
            "vacuum_multiplicity":1,"spatial_continuum_certified":False,
            "scope":"electric-only Z2 quantum mechanics on fixed spatial graph"}


def verify_electric_limit(mass_parameter,step,steps,bits,c):
    try:
        return _same(c,electric_limit(mass_parameter,step,steps,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def scaling_obstruction(rate,step):
    r,a=map(rational,(rate,step))
    if not 0<r<1 or a<=0:
        raise ValueError("strict temporal rate and positive step required")
    C,_,_,_,_=_geometry()
    k=min(c.bit_count() for c in C if c)
    return {"schema":"fixed-cube-electric-scaling-obstruction/v1",
            "rate":pack(r),"step":pack(a),"least_cycle_length":k,
            "physical_gap_lower":pack((1-r**k)/a),
            "fixed_rate_gap_diverges_as_step_vanishes":True,
            "scope":"electric-only fixed spatial graph; not an obstruction to all continuum gauge constructions"}


def verify_obstruction(rate,step,c):
    try:
        return _same(c,scaling_obstruction(rate,step))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
