"""Exact rational bounds for iterated finite-dimensional quartic elimination."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack
from mathos.research.polynomial_forms import _same


def trajectory(precision, couplings, variances, blocks):
    """Eliminate original coordinate labels in ordered, nonempty blocks.

    L=J-diag(12*l*v) must have a positive Gershgorin margin.
    Each exact marginal has Hessian >= Schur(L), without projecting its
    interaction back into a polynomial. No spatial rescaling is performed.
    """
    J = [list(map(rational, row)) for row in precision]
    l, v = list(map(rational, couplings)), list(map(rational, variances))
    n = len(J)
    if not n or len(l) != n or len(v) != n or any(len(row) != n for row in J):
        raise ValueError("dimension mismatch")
    if any(x < 0 for x in l) or any(x <= 0 for x in v):
        raise ValueError("nonnegative coupling and positive variance required")
    if any(J[i][j] != J[j][i] for i in range(n) for j in range(n)):
        raise ValueError("symmetric precision required")
    L = [[J[i][j] - (12*l[i]*v[i] if i == j else 0)
          for j in range(n)] for i in range(n)]
    margin = min(L[i][i]-sum(abs(L[i][j]) for j in range(n) if i != j)
                 for i in range(n))
    if margin <= 0:
        raise ValueError("positive uniform Gershgorin margin required")
    active = list(range(n))
    stages = []
    def snapshot():
        return {"retained": active[:],
                "hessian_lower_matrix": [[pack(x) for x in row] for row in L],
                "coordinate_curvature_upper_at_zero": [pack(J[i][i]-12*l[i]*v[i]) for i in active],
                "uniform_curvature_lower": pack(margin),
                "coordinate_variance_upper": pack(1/margin)}
    stages.append(snapshot())
    for block in blocks:
        if not block or any(type(i) is not int for i in block):
            raise ValueError("nonempty integer block required")
        for label in block:
            if label not in active or len(active) == 1:
                raise ValueError("unknown, repeated, or final coordinate")
            k = active.index(label)
            p = L[k][k]
            if p <= 0:
                raise ArithmeticError("nonpositive pivot")
            keep = [i for i in range(len(active)) if i != k]
            L = [[L[i][j]-L[i][k]*L[k][j]/p for j in keep] for i in keep]
            active.pop(k)
        stages.append(snapshot())
    return {"schema": "quartic-iterated-block-flow/v1", "stages": stages,
            "uniform_curvature_lower": pack(margin),
            "exact_marginal_semigroup": True, "polynomial_projection_used": False,
            "scope": "finite coordinate elimination; no continuum or rescaled RG trajectory"}


def verify_trajectory(precision, couplings, variances, blocks, certificate):
    try:
        return _same(certificate, trajectory(precision, couplings, variances, blocks))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def field_regulator(margin, radius):
    """Uniform coordinate tail via centered sub-Gaussian concentration."""
    from mathos.research.analytic_intervals import Grid
    m, r = map(rational, (margin, radius))
    if m <= 0 or r < 0:
        raise ValueError("positive curvature and nonnegative radius required")
    upper = min(Q(1), 2*Grid(64).exp((-m*r*r/2, -m*r*r/2))[1])
    return {"coordinate_tail_upper": pack(upper),
            "normalized_effective_action_lower_at_radius": pack(m*r*r/2)}
