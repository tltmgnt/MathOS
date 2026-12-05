"""Explicit product Einstein Ricci flow on round spheres and flat tori.

Each factor carries its fixed unit round metric or a fixed flat metric.
The product metric is scaled independently by c_i(t). For unit spheres
Ric(g0)=(n-1)g0, for flat factors Ric=0. Thus unnormalized Ricci flow
reduces exactly to c_i'=-2 lambda_i. No general flow existence, surgery,
or singularity classification is asserted.
"""
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _read(factors):
    if type(factors) is not list or not factors:
        raise ValueError("nonempty product of factors required")
    out=[]
    for f in factors:
        if type(f) is not dict or set(f)!={"kind","dimension","scale"}:
            raise ValueError("invalid factor")
        kind,n=f["kind"],f["dimension"]
        c=rational(f["scale"])
        if kind not in ("sphere","torus") or type(n) is not int or n<1 or c<=0:
            raise ValueError("invalid dimension, kind or positive scale")
        if kind=="sphere" and n<2:
            raise ValueError("round sphere factors require dimension >=2")
        out.append((kind,n,c,n-1 if kind=="sphere" else 0))
    return out


def ricci_flow(factors,time):
    fs=_read(factors)
    t=rational(time)
    if t<0:
        raise ValueError("nonnegative time required")
    times=[c/(2*lam) for _,_,c,lam in fs if lam]
    end=min(times) if times else None
    if end is not None and t>=end:
        raise ValueError("time at or beyond first shrinking factor extinction")
    rows=[]
    scalar=0
    ratio2=1
    for kind,n,c,lam in fs:
        scale=c-2*lam*t
        ric=lam/scale
        scalar+=n*ric
        ratio2*=(scale/c)**n
        rows.append({"kind":kind,"dimension":n,"initial_scale":pack(c),
                     "scale":pack(scale),"scale_derivative":pack(-2*lam),
                     "ricci_eigenvalue":pack(ric),"sectional_curvature":pack(1/scale if lam else 0)})
    return {"schema":"product-einstein-ricci-flow/v1","time":pack(t),"factors":rows,
            "scalar_curvature":pack(scalar),"volume_ratio_squared":pack(ratio2),
            "first_extinction":None if end is None else pack(end),
            "scope":"explicit product ansatz, not general Ricci flow"}


def verify_ricci(factors,time,c):
    try:
        return _same(c,ricci_flow(factors,time))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def interval_geometry(factors,start,end):
    """Exact uniform sectional curvature and volume-ratio bounds on a
    compact time interval strictly before extinction. Mixed sectional
    curvatures of a product are convex combinations of factor values
    and zero; these bounds are not Cheeger-Gromov compactness."""
    a,b=rational(start),rational(end)
    if b<a:
        raise ValueError("ordered time interval required")
    lo,hi=ricci_flow(factors,a),ricci_flow(factors,b)
    from mathos.research.analytic_intervals import unpack
    upper=max(unpack(f["sectional_curvature"]) for f in hi["factors"])
    return {"schema":"product-ricci-interval/v1","start":lo,"end":hi,
            "sectional_lower":pack(0),"sectional_upper":pack(upper),
            "volume_ratio_squared_lower":hi["volume_ratio_squared"]}


def verify_interval(factors,start,end,c):
    try:
        return _same(c,interval_geometry(factors,start,end))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
