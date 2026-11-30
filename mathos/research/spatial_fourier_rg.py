"""Finite graph Gaussian shell integration of positive Fourier weights.

Coefficients are real, symmetric under frequency reversal, and rational.
Covariance is a nonnegative diagonal plus edge rank-one contributions.
The constant Fourier coefficient is normalized to one at every scale.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid, pack, rational
from mathos.research.polynomial_forms import _same


def _data(sites, modes, weight):
    if type(sites) is not int or sites < 1:
        raise ValueError("positive integer site count required")
    w = rational(weight)
    if w < 1:
        raise ValueError("support weight must be at least one")
    coeff = {}
    for k, a in modes:
        k = tuple(k)
        if len(k) != sites or any(type(x) is not int for x in k) or not any(k):
            raise ValueError("nonzero integral frequency of correct dimension required")
        if k in coeff:
            raise ValueError("duplicate frequency")
        coeff[k] = rational(a)
    if any(coeff.get(tuple(-x for x in k)) != a for k, a in coeff.items()):
        raise ValueError("real even Fourier coefficients required")
    return w, {k: a for k, a in coeff.items() if a}


def _shell(sites, diagonal, edges):
    d = list(map(rational, diagonal))
    if len(d) != sites or min(d) < 0:
        raise ValueError("nonnegative diagonal variance at every site required")
    E = []
    for i, j, v in edges:
        v = rational(v)
        if (type(i) is not int or type(j) is not int or
                not 0 <= i < j < sites or v < 0):
            raise ValueError("ordered distinct sites and nonnegative edge variance required")
        E.append((i, j, v))
    return d, E


def _energy(k, d, E):
    return sum(v*x*x for x, v in zip(k, d)) + sum(
        v*(k[i]+k[j])**2 for i, j, v in E)


def _norm(sites, coeff, weight):
    global_norm = Q(0)
    anchored = [Q(0)]*sites
    for k, a in coeff.items():
        support = [i for i, x in enumerate(k) if x]
        term = a*weight**len(support)
        global_norm += term
        for i in support:
            anchored[i] += term
    return global_norm, max(anchored)


def flow(sites, modes, shells, weight=2, high_support=2, direction=None, bits=48):
    """Certified spatial shell flow and nonlinear effective-action diagnostics.

    modes excludes the constant 1. Each shell is (diagonal, edges), and
    an edge (i,j,v) contributes v*(e_i+e_j)(e_i+e_j)^T to covariance.
    """
    w, coeff = _data(sites, modes, weight)
    if type(high_support) is not int or not 1 <= high_support <= sites:
        raise ValueError("high support threshold must lie within the graph size")
    u = [Q(1)]*sites if direction is None else list(map(rational, direction))
    if len(u) != sites:
        raise ValueError("direction of correct dimension required")
    G = Grid(bits)
    eta, anchored = _norm(sites, {k: abs(a) for k,a in coeff.items()}, w)
    if eta >= 1:
        raise ValueError("global weighted activity norm must be <1 for log expansion")
    energies = {k: Q(0) for k in coeff}
    floor = Q(0)
    records = []
    for diagonal, edges in shells:
        d, E = _shell(sites, diagonal, edges)
        floor += min(d)
        for k in coeff:
            energies[k] += _energy(k, d, E)
        # Exact multiplier exp(-sum_shell k^T C k/2); outward intervals.
        intervals = {k: G.scale_by(G.exp(G.box(-energies[k]/2)), a)
                     for k,a in coeff.items()}
        upper = {k: max(abs(lo), abs(hi)) for k,(lo,hi) in intervals.items()}
        observed, anchor_observed = _norm(sites, upper, w)
        q = G.exp(G.box(-floor/2))[1]
        q_high = G.exp(G.box(-floor*high_support/2))[1]
        bound = min(eta, observed, q*eta)
        high_initial, high_anchor = _norm(sites, {
            k: abs(a) for k,a in coeff.items() if sum(x != 0 for x in k) >= high_support}, w)
        high_observed, _ = _norm(sites, {
            k: a for k,a in upper.items() if sum(x != 0 for x in k) >= high_support}, w)
        # V=-log(1+f) in the weighted Wiener algebra. Difference V+f.
        rem = bound**2/(2*(1-bound))
        # At x=0: W even; Hessian V = -W''/W. For directional fourth
        # derivative V''''=-W''''/W+3(W''/W)^2.
        value, second, fourth = G.box(1), G.box(0), G.box(0)
        for k, interval in intervals.items():
            dot = sum(x*y for x,y in zip(k,u))
            value = G.add(value, interval)
            second = G.add(second, G.scale_by(interval, dot**2))
            fourth = G.add(fourth, G.scale_by(interval, dot**4))
        value = max(value[0], 1-bound), min(value[1], 1+bound)
        mass = G.div(second, value)
        quartic = G.scale_by(G.sub(G.scale_by(G.square(mass),3), G.div(fourth,value)), Q(1,24))
        records.append({
            "cumulative_diagonal_floor": pack(floor),
            "activity_norm_upper": pack(bound),
            "anchored_activity_norm_upper": pack(min(anchored, anchor_observed, q*anchored)),
            "high_support_activity_norm_upper": pack(min(high_initial, high_observed, q_high*high_initial)),
            "high_support_anchored_norm_upper": pack(min(high_anchor,q_high*high_anchor)),
            "linear_contraction_upper": pack(q),
            "high_support_contraction_upper": pack(q_high),
            "nonlinear_log_remainder_norm_upper": pack(rem),
            "new_support_activity_norm_upper": pack(rem),
            "weight_at_zero_interval": list(map(pack,value)),
            "directional_squared_mass_interval": list(map(pack,mass)),
            "directional_quartic_interval": list(map(pack,quartic)),
            "fourier_coefficients": [{"frequency": list(k), "interval": list(map(pack,intervals[k]))}
                                     for k in sorted(intervals)]})
    return {"schema": "finite-spatial-fourier-shell-rg/v1",
            "initial_activity_norm": pack(eta), "initial_anchored_norm": pack(anchored),
            "stages": records,
            "scope": "bounded periodic finite graph weights; no spatial rescaling, local Wick field or continuum RG certification"}


def verify_flow(sites, modes, shells, certificate, **kwargs):
    try:
        return _same(certificate, flow(sites, modes, shells, **kwargs))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False
