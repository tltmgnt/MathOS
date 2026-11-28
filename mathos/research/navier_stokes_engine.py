"""Exact Fourier-Galerkin research for incompressible periodic Navier-Stokes.

Three-dimensional, real-valued trigonometric vector fields on the torus
(R/2pi Z)^3, unforced, with rational viscosity. All coefficient operations
are exact Gaussian rational arithmetic. This is a finite spectral model,
not a regularity or global existence proof for the full PDE.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational, pack

_Z = (Fraction(0), Fraction(0))
_V = (_Z, _Z, _Z)
_K0 = (0, 0, 0)


def _add(a, b):
    return a[0]+b[0], a[1]+b[1]


def _neg(a):
    return -a[0], -a[1]


def _scale(a, q):
    return a[0]*q, a[1]*q


def _mul(a, b):
    return a[0]*b[0]-a[1]*b[1], a[0]*b[1]+a[1]*b[0]


def _i(a):
    return -a[1], a[0]


def _conj(a):
    return a[0], -a[1]


def _sum(values):
    result = _Z
    for x in values:
        result = _add(result, x)
    return result


def _dot(k, u):
    return _sum(_scale(a, q) for q, a in zip(k,u))


def _norm(k):
    return sum(x*x for x in k)


def _norm2(u):
    return sum(x*x+y*y for x,y in u)


def _vadd(a,b):
    return tuple(_add(x,y) for x,y in zip(a,b))


def _vscale(a,q):
    return tuple(_scale(x,q) for x in a)


def _inner(a,b):
    return sum(x*u+y*v for (x,y),(u,v) in zip(a,b))


def _mode(k):
    if type(k) not in (tuple,list) or len(k)!=3 or any(type(x) is not int for x in k):
        raise ValueError("expected three integer Fourier coordinates")
    return tuple(k)


def _opposite(k):
    return tuple(-x for x in k)


def _coeff(z):
    if type(z) not in (tuple,list) or len(z)!=2:
        raise ValueError("expected complex rational pair")
    return tuple(rational(x) for x in z)


def _field(rows):
    if type(rows) is not list:
        raise ValueError("expected coefficient rows")
    seen, out = set(), {}
    for row in rows:
        if type(row) is not dict or set(row)!={"k","u"}:
            raise ValueError("invalid coefficient row")
        k = _mode(row["k"])
        u = row["u"]
        if k in seen or type(u) not in (tuple,list) or len(u)!=3:
            raise ValueError("duplicate mode or invalid vector")
        seen.add(k)
        value = tuple(_coeff(z) for z in u)
        if value != _V:
            out[k] = value
    return out


def _validate(modes, rows, viscosity):
    if type(modes) is not list:
        raise ValueError("expected explicit Galerkin mode list")
    s = set(_mode(k) for k in modes)
    if len(s)!=len(modes) or any(_opposite(k) not in s for k in s):
        raise ValueError("Galerkin modes must be unique and symmetric")
    u = _field(rows)
    nu = rational(viscosity)
    if nu < 0 or not set(u)<=s:
        raise ValueError("invalid viscosity or out-of-space velocity")
    for k,v in u.items():
        if u.get(_opposite(k),_V)!=tuple(_conj(z) for z in v):
            raise ValueError("velocity must be real via conjugate symmetry")
        if _dot(k,v)!=_Z:
            raise ValueError("velocity must be divergence free")
    return s,u,nu


def _project(k,v):
    d = _norm(k)
    if not d:
        return v
    a = _scale(_dot(k,v),Fraction(1,d))
    return tuple(_add(z,_scale(a,-q)) for q,z in zip(k,v))


def _nonlinear(u):
    """Full convolution of (u dot grad)u, including discarded modes."""
    result = {}
    for p,v in u.items():
        for q,w in u.items():
            k = tuple(a+b for a,b in zip(p,q))
            a = _i(_dot(q,v))
            term = tuple(_mul(a,z) for z in w)
            result[k] = _vadd(result.get(k,_V),term)
    return {k:v for k,v in result.items() if v!=_V}


def _rhs(u,nu,b):
    result = {}
    for k in set(u)|set(b):
        v = _vadd(_vscale(u.get(k,_V),-nu*_norm(k)),
                  _vscale(_project(k,b.get(k,_V)),-1))
        if v!=_V:
            result[k]=v
    return result


def _pack_field(u):
    return [{"k":list(k),"u":[[pack(a),pack(b)] for a,b in u[k]]}
            for k in sorted(u)]


def _pack_scalar_field(p):
    return [{"k":list(k),"p":[pack(x) for x in p[k]]} for k in sorted(p)]


def _sobolev(u,order):
    if type(order) is not int or order<0:
        raise ValueError("Sobolev order must be a nonnegative integer")
    return sum(((1+_norm(k))**order*_norm2(v) for k,v in u.items()),Fraction(0))


def _certificate(modes,rows,viscosity,orders):
    s,u,nu = _validate(modes,rows,viscosity)
    if type(orders) is not list or any(type(j) is not int or j<0 for j in orders):
        raise ValueError("expected nonnegative integer Sobolev orders")
    b = _nonlinear(u)
    full = _rhs(u,nu,b)
    rhs = {k:v for k,v in full.items() if k in s}
    leak = {k:v for k,v in full.items() if k not in s}
    pressure = {k:_scale(_i(_dot(k,v)),Fraction(1,_norm(k)))
                for k,v in b.items() if k!=_K0}
    pressure = {k:v for k,v in pressure.items() if v!=_Z}
    energy = sum((_norm2(v) for v in u.values()),Fraction(0))/2
    diss = sum((_norm(k)*_norm2(v) for k,v in u.items()),Fraction(0))
    rate = sum((_inner(v,rhs.get(k,_V)) for k,v in u.items()),Fraction(0))
    transport = sum((_inner(v,b.get(k,_V)) for k,v in u.items()),Fraction(0))
    gradient_bound = sum((sum(abs(q) for q in k)*
                          sum(abs(a)+abs(b) for a,b in v)
                          for k,v in u.items()),Fraction(0))
    mean_zero = _K0 not in u
    # These exact identities are invariants of symmetric orthogonal truncation.
    if (transport != 0 or rate != -nu*diss or
            any(_dot(k,v)!=_Z for k,v in full.items()) or
            full.get(_K0,_V)!=_V or
            (mean_zero and diss<2*energy)):
        raise ArithmeticError("Fourier conservation identity failed")
    return {"version":"fourier-ns/v1","modes":[list(k) for k in sorted(s)],
            "velocity":_pack_field(u),"viscosity":pack(nu),
            "orders":orders[:],"nonlinear":_pack_field(b),
            "pressure":_pack_scalar_field(pressure),"rhs":_pack_field(rhs),
            "discarded_rhs":_pack_field(leak),
            "energy":pack(energy),"gradient_l2_squared":pack(diss),
            "energy_rate":pack(rate),"transport_energy":pack(transport),
            "mean_zero":mean_zero,
            "poincare_gap":pack(diss-2*energy) if mean_zero else None,
            "sobolev_squared":[pack(_sobolev(u,j)) for j in orders],
            "gradient_l1_fourier_bound":pack(gradient_bound),
            "status":"stationary_full_pde" if not full else
                     "instantaneous_full_rhs_retained" if not leak else
                     "galerkin_only"}


def certify(modes,rows,viscosity,*,orders=None):
    """Certify instantaneous spectral identities and full-PDE leakage.

    The stationary status means the input trigonometric polynomial, held
    constant in time with the computed pressure, is an exact unforced
    solution. Other statuses say nothing about long-time closure.
    """
    return _certificate(modes,rows,viscosity,[0,1,2] if orders is None else orders)


def verify(modes,rows,viscosity,certificate):
    """Recompute from the exact external velocity and truncation contract."""
    try:
        return certificate==_certificate(modes,rows,viscosity,certificate["orders"])
    except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError,ArithmeticError):
        return False


def cube_modes(radius):
    """Generate a symmetric Fourier cube; no predetermined radius ceiling."""
    if type(radius) is not int or radius<0:
        raise ValueError("nonnegative integer radius required")
    from itertools import product
    return [list(k) for k in product(range(-radius,radius+1),repeat=3)]
