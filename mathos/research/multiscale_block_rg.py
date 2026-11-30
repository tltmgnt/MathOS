"""Exact rational certificates for finite-dimensional multiscale elimination.

The analytic marginalization theorem is documented in MULTISCALE_EFFECTIVE_RG.md.
Matrices represent lower Hessian bounds, not polynomial fits to the marginal.
"""
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.polynomial_forms import _same


def eliminate(precision, couplings, variances, order):
    """Propagate a Hessian matrix lower bound through ordered coordinate blocks."""
    H = [list(map(rational, row)) for row in precision]
    n = len(H)
    l, v = list(map(rational, couplings)), list(map(rational, variances))
    if not n or any(len(row) != n for row in H) or len(l) != n or len(v) != n:
        raise ValueError("inconsistent dimensions")
    if any(H[i][j] != H[j][i] for i in range(n) for j in range(n)):
        raise ValueError("symmetric precision required")
    if min(l) < 0 or min(v) < 0:
        raise ValueError("nonnegative quartic couplings and variances required")
    for i in range(n):
        H[i][i] -= 12*l[i]*v[i]
    m = min(H[i][i]-sum(abs(H[i][j]) for j in range(n) if j != i)
            for i in range(n))
    if m <= 0:
        raise ValueError("positive Gershgorin Hessian margin required")
    labels = list(range(n))
    steps = []

    def matrix():
        return [[pack(x) for x in row] for row in H]

    initial = matrix()
    for label in order:
        if type(label) is not int or label not in labels or len(labels) == 1:
            raise ValueError("distinct valid eliminated coordinates; retain at least one")
        k = labels.index(label)
        keep = [i for i in range(len(H)) if i != k]
        pivot = H[k][k]
        if pivot < m:
            raise ArithmeticError("lost certified lower bound")
        H = [[H[i][j]-H[i][k]*H[k][j]/pivot for j in keep] for i in keep]
        labels.remove(label)
        steps.append({"eliminated": label, "retained": labels[:],
                      "pivot": pack(pivot), "hessian_lower_matrix": matrix(),
                      "uniform_curvature_lower": pack(m)})
    return {"schema": "multiscale-coordinate-elimination/v1", "initial": initial,
            "steps": steps, "retained": labels, "final": matrix(),
            "uniform_curvature_lower": pack(m),
            "scope": "finite coordinate marginals; no continuum or gauge limit"}


def verify_eliminate(precision, couplings, variances, order, certificate):
    try:
        return _same(certificate, eliminate(precision, couplings, variances, order))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def large_field(margin, radius, bits=48):
    """Coordinate tail and normalized action regulator for even convex marginals."""
    m, R = map(rational, (margin, radius))
    if m <= 0 or R < 0:
        raise ValueError("positive curvature and nonnegative radius required")
    G = Grid(bits)
    return {"action_quadratic_lower_at_radius": pack(m*R*R/2),
            "coordinate_tail_upper": pack(min(1, 2*G.exp(G.box(-m*R*R/2))[1])),
            "scope": "one coordinate; union bound required for many coordinates"}
