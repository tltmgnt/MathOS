"""Scalar Gaussian shell semigroup and certified running Taylor coefficients.

The interacting input is U(x)=m*x^2/2+g*x^4, m>0, g>=0.
The shell action is -log E exp(-U(x+N(0,t))), normalized at zero.
All coefficient intervals use exact rational arithmetic and Gaussian tails.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.polynomial_forms import _same


def _interval(a):
    return list(map(pack, a))


def _moment_integrals(k, g, radius, cells, grid):
    # Even integrals: integrate only the positive half-line (factor cancels).
    # On each cell y^p increases and exp(-k*y^2/2-g*y^4) decreases.
    step = radius/cells
    def weight(y):
        z = -k*y*y/2-g*y**4
        return grid.exp((z,z))
    weights = [weight(i*step) for i in range(cells+1)]
    edge = grid.exp((-k*radius**2/2, -k*radius**2/2))[1]
    tail = edge/(k*radius)
    result = []
    for p in (0,2,4):
        if p:
            tail = radius**(p-1)*edge/k+(p-1)*tail/k
        lo = sum(step*(i*step)**p*weights[i+1][0] for i in range(cells))
        hi = sum(step*((i+1)*step)**p*weights[i][1] for i in range(cells))
        result.append(grid.box(lo, hi+tail))
    return result


def coefficients(mass, coupling, variance, radius=6, cells=256, bits=64):
    """Enclose F''(0), F''''(0)/24 and a global sixth-order remainder."""
    m,g,t,r = map(rational,(mass,coupling,variance,radius))
    if m <= 0 or g < 0 or t < 0 or r <= 0:
        raise ValueError("positive mass/radius and nonnegative coupling/variance required")
    if type(cells) is not int or cells < 1 or type(bits) is not int or bits < 1:
        raise ValueError("positive integer resolution required")
    lower = m/(1+m*t)
    if t == 0:
        mass_box, quartic_box, remainder = (m,m),(g,g),Q(0)
    elif g == 0:
        mass_box, quartic_box, remainder = (lower,lower),(Q(0),Q(0)),Q(0)
    else:
        grid = Grid(bits)
        k = m+1/t
        z,i2,i4 = _moment_integrals(k,g,r,cells,grid)
        if z[0] <= 0:
            raise ValueError("quadrature denominator unresolved; increase resolution")
        e2,e4 = grid.div(i2,z),grid.div(i4,z)
        e2 = (max(Q(0),e2[0]),min(1/k,e2[1]))
        if e2[0] > e2[1]:
            raise ArithmeticError("inconsistent second-moment enclosure")
        mb = grid.sub(grid.box(1/t),grid.scale_by(e2,1/t**2))
        mass_box = (max(lower,mb[0]),min(1/t,mb[1]))
        cumulant4 = grid.sub(e4,grid.scale_by(grid.square(e2),3))
        quartic_box = grid.scale_by(cumulant4,-1/(24*t**4))
        # All real tilts retain curvature k. Centered moments obey
        # E|Y-EY|^(2j)<=2*j!*(2/k)^j, and variance<=1/k.
        # |kappa6| <= mu6+25*mu2*mu4+30*mu2^3 <= 526/k^3.
        remainder = Q(526,720)/(k**3*t**6)
    return {"schema":"scalar-gaussian-shell-flow/v1",
            "total_shell_variance":pack(t),
            "curvature_lower":pack(lower),
            "running_mass_interval":_interval(mass_box),
            "running_quartic_interval":_interval(quartic_box),
            "sixth_order_remainder_norm_upper":pack(remainder),
            "remainder_norm":"sup_{x != 0} |F(x)-F''(0)x^2/2-F''''(0)x^4/24|/|x|^6",
            "scope":"exact scalar heat semigroup; no spatial field covariance or RG fixed point"}


def trajectory(mass,coupling,shells,radius=6,cells=256,bits=64):
    m,g = map(rational,(mass,coupling))
    t = Q(0)
    stages = [coefficients(m,g,t,radius,cells,bits)]
    for s in shells:
        s = rational(s)
        if s < 0:
            raise ValueError("shell variance must be nonnegative")
        t += s
        stages.append(coefficients(m,g,t,radius,cells,bits))
    return {"schema":"scalar-shell-trajectory/v1","stages":stages,
            "uniform_curvature_lower":stages[-1]["curvature_lower"],
            "exact_shell_semigroup":True,"polynomial_projection_used":False}


def verify_trajectory(mass,coupling,shells,radius,cells,bits,certificate):
    try:
        return _same(certificate,trajectory(mass,coupling,shells,radius,cells,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def canonical_power(dimension,degree):
    """Engineering scaling only, at the Gaussian fixed point."""
    if type(dimension) is not int or dimension < 1 or type(degree) is not int or degree < 0:
        raise ValueError("positive integer dimension and nonnegative degree required")
    y = Q(dimension)-Q(degree*(dimension-2),2)
    return {"exponent":pack(y),"classification":"relevant" if y>0 else "irrelevant" if y<0 else "marginal",
            "scope":"derivative-free scalar monomial, Gaussian engineering dimension"}


def cutoff_diagnostic(bare_mass,coupling,point_variances,target):
    """Check the bare Wick Hessian sufficient condition at supplied cutoffs."""
    m,g,a = map(rational,(bare_mass,coupling,target))
    vs = list(map(rational,point_variances))
    if g < 0 or a <= 0 or not vs or min(vs) < 0:
        raise ValueError("nonnegative coupling/variances and positive target required")
    margins = [m-12*g*v for v in vs]
    return {"margins":list(map(pack,margins)),
            "bare_mass_required":list(map(pack,(a+12*g*v for v in vs))),
            "target_met_at_all_supplied_cutoffs":min(margins)>=a,
            "continuum_limit_certified":False,"nonexistence_inferred":False}
