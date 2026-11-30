"""Scalar Gaussian shell RG with rational running-parameter enclosures."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.polynomial_forms import _same


def _moments(rho, coupling, radius, cells, bits):
    """Unnormalized even moments of exp(-rho*y^2/2-coupling*y^4), y>=0."""
    G = Grid(bits)
    if radius <= 0 or type(cells) is not int or cells < 1:
        raise ValueError("positive quadrature radius and cell count required")
    h = radius/cells
    totals = {k: (Q(0), Q(0)) for k in (0, 2, 4)}
    def weight(y):
        return G.exp(G.box(-rho*y*y/2-coupling*y**4))
    left = weight(Q(0))
    for i in range(cells):
        x, y = i*h, (i+1)*h
        right = weight(y)
        for k in totals:
            lo, hi = totals[k]
            totals[k] = lo+h*x**k*right[0], hi+h*y**k*left[1]
        left = right
    e = G.exp(G.box(-rho*radius**2/2))[1]
    tail = e/(rho*radius)
    for k in totals:
        if k:
            tail = radius**(k-1)*e/rho+(k-1)*tail/rho
        lo, hi = totals[k]
        totals[k] = G.box(lo, hi+tail)
    if totals[0][0] <= 0:
        raise ValueError("quadrature denominator unresolved; increase precision or cells")
    return G, G.div(totals[2], totals[0]), G.div(totals[4], totals[0])


def flow(mass, coupling, shells, field_radius=1, quadrature_radius=8, cells=128, bits=48):
    """Each shell is (variance, field dilation), with exact normalized composition.

    U_0=a*x^2/2+l*x^4, a is squared mass after Wick subtraction.
    U_j(x)=-log E exp(-U_{j-1}(r*x+Z_s)), normalized at zero.
    """
    a, l, R, L = map(rational, (mass, coupling, field_radius, quadrature_radius))
    if a <= 0 or l < 0 or R < 0 or L <= 0:
        raise ValueError("positive mass and quadrature radius, nonnegative coupling/radius")
    if type(cells) is not int or cells < 1 or type(bits) is not int or bits < 1:
        raise ValueError("positive integer quadrature resources required")
    S, A = Q(0), Q(1)
    stages = []
    margins = [a]
    for variance, dilation in shells:
        s, r = map(rational, (variance, dilation))
        if s < 0 or r <= 0:
            raise ValueError("nonnegative shell variance and positive dilation required")
        S += A*A*s
        A *= r
        lower = A*A*a/(1+a*S)
        margins.append(lower)
        if not S or not l:
            m = (lower, lower)
            c = (l*A**4, l*A**4)
            rem = Q(0)
        else:
            rho = a+1/S
            G, m2, m4 = _moments(rho, l, L, cells, bits)
            m2 = max(Q(0), m2[0]), min(1/rho, m2[1])
            m4 = max(Q(0), m4[0]), min(16/rho**2, m4[1])
            if m2[0] > m2[1] or m4[0] > m4[1]:
                raise ArithmeticError("inconsistent moment bounds")
            m = (max(lower, A*A*(1/S-m2[1]/S**2)),
                 A*A*(1/S-m2[0]/S**2))
            k4 = G.sub(m4, G.scale_by(G.square(m2), 3))
            c = G.scale_by(k4, -A**4/(24*S**4))
            # Sixth centered cumulant bound under every real linear tilt.
            rem = Q(526, 720)*A**6*R**6/(S**6*rho**3)
        stages.append({"total_variance": pack(S), "field_dilation": pack(A),
                       "global_curvature_lower": pack(lower),
                       "running_squared_mass_interval": list(map(pack, m)),
                       "running_quartic_interval": list(map(pack, c)),
                       "remainder_sup_on_radius": pack(rem),
                       "normalized_action_lower_at_radius": pack(lower*R*R/2)})
    return {"schema": "scalar-gaussian-shell-rg/v1", "stages": stages,
            "field_radius": pack(R),
            "uniform_curvature_lower": pack(min(margins)),
            "scope": "scalar shell semigroup; no spatial interacting RG closure"}


def verify_flow(mass, coupling, shells, certificate, **kwargs):
    try:
        return _same(certificate, flow(mass, coupling, shells, **kwargs))
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return False


def engineering_scaling(dimension, block_factor, degree):
    """Canonical no-derivative monomial scaling at the Gaussian fixed point."""
    if type(dimension) is not int or dimension < 2 or type(degree) is not int or degree < 0 or degree % 2:
        raise ValueError("integer dimension >=2 and nonnegative even degree required")
    b = rational(block_factor)
    if b <= 1:
        raise ValueError("block factor must exceed one")
    e = dimension-(degree//2)*(dimension-2)
    return {"engineering_exponent": e, "linearized_factor": pack(b**e),
            "classification": "relevant" if e > 0 else "irrelevant" if e < 0 else "marginal",
            "scope": "Gaussian canonical power counting; no interacting eigenvalue claim"}


def continuum_diagnostic(mass, coupling, variance, target_margin):
    """Check a supplied Wick variance against a required bare convexity margin."""
    a, l, v, m = map(rational, (mass, coupling, variance, target_margin))
    if a <= 0 or l < 0 or v < 0 or m <= 0:
        raise ValueError("positive mass/margin and nonnegative coupling/variance required")
    curvature = a-12*l*v
    return {"zero_mode_curvature": pack(curvature),
            "required_bare_mass": pack(m+12*l*v),
            "margin_met": curvature >= m,
            "global_strict_convexity_excluded": curvature <= 0,
            "continuum_limit_certified": False, "nonexistence_inferred": False,
            "nonabelian_extension_certified": False}
