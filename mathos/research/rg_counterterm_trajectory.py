"""Conditional counterterm and irrelevant-sector trajectory certificates.

All bounds on nonlinear spatial RG maps are supplied hypotheses, not
derived for the local Wick-quartic theory.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid, pack, rational
from mathos.research.polynomial_forms import _same


def trajectory(initial_error, initial_remainder, amplification, contraction,
               feedback, quadratic, mass_budget, remainder_budget, sources):
    """Propagate a coupled majorant on mass error and irrelevant norm.

    |e'| <= A |e| + B r + u, r' <= q r + K (|e|+r)^2 + v.
    Sources are nonnegative bounds on counterterm and irrelevant defects.
    """
    e, z, A, q, B, K, E, Z = map(rational, (
        initial_error, initial_remainder, amplification, contraction,
        feedback, quadratic, mass_budget, remainder_budget))
    if min(e,z,A,q,B,K,E,Z) < 0 or q >= 1 or E <= 0 or Z <= 0:
        raise ValueError("nonnegative bounds, positive budgets and q<1 required")
    if e > E or z > Z:
        raise ValueError("initial state outside certified budgets")
    rows = []
    all_inside = True
    for u, v in sources:
        u, v = map(rational, (u,v))
        if min(u,v) < 0:
            raise ValueError("nonnegative source bounds required")
        invariant = A*E+B*Z+u <= E and q*Z+K*(E+Z)**2+v <= Z
        e, z = A*e+B*z+u, q*z+K*(e+z)**2+v
        all_inside = all_inside and e <= E and z <= Z
        rows.append({"mass_error_upper": pack(e), "irrelevant_norm_upper": pack(z),
                     "budget_invariant_for_step": invariant,
                     "within_budgets": e <= E and z <= Z})
        if not all_inside:
            break
    return {"schema": "conditional-rg-counterterm-trajectory/v1", "stages": rows,
            "all_requested_stages_certified": all_inside,
            "physical_recurrence_established": False, "continuum_limit_certified": False,
            "scope": "conditional majorant recursion on supplied local RG bounds"}


def verify_trajectory(*args, certificate):
    try:
        return _same(certificate, trajectory(*args))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def counterterm_interval(target, response, correction_lower, correction_upper):
    """Solve m_phys = response*m_bare + correction, response>0."""
    m, A, lo, hi = map(rational, (target,response,correction_lower,correction_upper))
    if A <= 0 or lo > hi:
        raise ValueError("positive response and ordered correction interval required")
    return {"bare_mass_interval": list(map(pack, ((m-hi)/A, (m-lo)/A))),
            "midpoint_tuning": pack((m-(lo+hi)/2)/A),
            "midpoint_physical_error_upper": pack((hi-lo)/2),
            "scope": "conditional affine response; no derived continuum counterterm"}


def su2_loop_heat(modes, heat_times, weight=1, bits=48):
    """Single closed SU(2) loop class-function heat evolution.

    W=1+sum a_n chi_n/(n+1), n>=1; Casimir normalized to n(n+2).
    Heat convolution is conjugation-equivariant, not a lattice blocking map.
    """
    w = rational(weight)
    if w < 1:
        raise ValueError("weight >=1 required")
    a = {}
    for n, c in modes:
        if type(n) is not int or n < 1 or n in a:
            raise ValueError("distinct positive highest weights required")
        a[n] = rational(c)
    eta = sum(abs(c)*w**n for n,c in a.items())
    if eta >= 1:
        raise ValueError("positive weight requires activity norm <1")
    G = Grid(bits)
    T = Q(0)
    stages = []
    for t in heat_times:
        t = rational(t)
        if t < 0:
            raise ValueError("nonnegative heat time required")
        T += t
        intervals = {n:G.scale_by(G.exp(G.box(-T*n*(n+2))),c)
                     for n,c in a.items()}
        q = G.exp(G.box(-3*T))[1]
        norm = min(eta, q*eta, sum(max(abs(lo),abs(hi))*w**n
                                   for n,(lo,hi) in intervals.items()))
        stages.append({"total_heat_time":pack(T), "activity_norm_upper":pack(norm),
                       "positive_weight_lower":pack(1-norm),
                       "log_remainder_norm_upper":pack(norm**2/(2*(1-norm))),
                       "coefficients":[{"highest_weight":n,"interval":list(map(pack,intervals[n]))}
                                       for n in sorted(a)]})
    return {"schema":"su2-single-loop-heat-rg/v1","stages":stages,
            "gauge_invariant_under_loop_conjugation":True,
            "nonabelian_spatial_blocking_certified":False,
            "scope":"single closed loop, central SU(2) heat evolution; no Yang-Mills continuum limit"}
