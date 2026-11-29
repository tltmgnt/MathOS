"""Finite torsion subgroup certificates and extension-field trace data."""
from mathos.research import bsd_engine as ec
from mathos.research.polynomial_forms import _same


def torsion_subgroup(curve,points,primes):
    E=ec._curve(curve)
    if type(points) is not list or not 1<=len(points)<=64:
        raise ValueError("1..64 subgroup points required")
    ps=[ec.point(E,P) for P in points]
    index={P:i for i,P in enumerate(ps)}
    if len(index)!=len(ps) or None not in index:
        raise ValueError("distinct subgroup points including infinity required")
    table=[]
    for P in ps:
        row=[]
        for Q in ps:
            R=ec._add(E,P,Q)
            if R not in index:
                raise ValueError("subgroup not closed")
            row.append(index[R])
        table.append(row)
    bound=ec.torsion_bound(E,primes)
    n=len(ps)
    B=bound["divides"]
    if B%n:
        raise ArithmeticError("subgroup order contradicts torsion bound")
    return {"schema":"rational-torsion-subgroup/v1","curve":E,
            "points":[ec._pack_point(P) for P in ps],"addition_table":table,
            "identity_index":index[None],"order":n,"torsion_bound":bound,
            "full_torsion_certified":n==B}


def verify_torsion(curve,points,primes,c):
    try:
        return _same(c,torsion_subgroup(curve,points,primes))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def extension_counts(curve,prime,degree):
    if type(degree) is not int or not 1<=degree<=256:
        raise ValueError("extension degree 1..256 required")
    local=ec.local_factor(curve,prime)
    a=local["trace"]
    traces=[2,a]
    for _ in range(2,degree+1):
        traces.append(a*traces[-1]-prime*traces[-2])
    counts=[prime**k+1-traces[k] for k in range(1,degree+1)]
    if any(traces[k]**2>4*prime**k for k in range(1,degree+1)):
        raise ArithmeticError("extension Hasse bound failed")
    return {"schema":"elliptic-extension-counts/v1","local":local,
            "degree":degree,"frobenius_power_traces":traces[1:],
            "extension_point_counts":counts,
            "scope":"classical Frobenius characteristic polynomial of good reduction"}


def verify_extension(curve,prime,degree,c):
    try:
        return _same(c,extension_counts(curve,prime,degree))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
