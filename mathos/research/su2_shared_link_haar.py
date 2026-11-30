"""Exact Haar integral of a shared SU(2) link in Wilson-type weights.

Unit quaternions identify normalized Haar measure with uniform S^3.
All numerical enclosures are rational; no gauge fixing or continuum claim.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.su2_path_blocking import unit
from mathos.research.polynomial_forms import _same


def _haar(z, order):
    if z<0 or type(order) is not int or not 0<=order<=512:
        raise ValueError("nonnegative squared source and bounded integer order required")
    term=total=Q(1)
    for n in range(1,order+1):
        term*=z/(4*n*(n+1))
        total+=term
    first=term*z/(4*(order+1)*(order+2))
    ratio=z/(4*(order+2)*(order+3))
    if ratio>=1:
        raise ValueError("increase Haar series order for a geometric tail")
    return total,total+first/(1-ratio)


def _log_interval(a,b,bits):
    grid=Grid(bits)
    def log(q):
        return grid.sub(grid.log_int(q.numerator),grid.log_int(q.denominator))
    return log(a)[0],log(b)[1]


def _source(staples):
    h=[Q(0)]*4
    norms=[]
    for beta,path in staples:
        beta=rational(beta)
        a=unit(path)
        # Re(U A^-1) = dot(U,A), A has same endpoint covariance as U.
        for i in range(4):
            h[i]+=beta*a[i]
        norms.append(beta**2)
    return sum(x*x for x in h),norms


def integrate(staples,order=12,bits=64):
    """Integrate exp(sum beta_j Re(U A_j^-1)) over one common link.

    Return the normalized Haar partition, log weight and induced connected
    log weight after subtracting each individual staple contribution.
    """
    z,norms=_source(staples)
    a,b=_haar(z,order)
    lo,hi=_log_interval(a,b,bits)
    lo=max(Q(0),lo,z/8-z*z/128)
    hi=min(hi,z/8)
    singles=[_log_interval(*_haar(x,order),bits) for x in norms]
    connected=(lo-sum(y for x,y in singles),hi-sum(x for x,y in singles))
    leading=(z-sum(norms))/8
    # For f(z)=log I(z): 0 <= z/8-f(z) <= z^2/128.
    remainder=( -z*z/128, sum(x*x for x in norms)/128 )
    connected=(max(connected[0],leading+remainder[0]),
               min(connected[1],leading+remainder[1]))
    if lo>hi or connected[0]>connected[1]:
        raise ArithmeticError("inconsistent Haar enclosure")
    return {"schema":"su2-shared-link-haar/v1","squared_source":pack(z),
            "partition_interval":list(map(pack,(a,b))),
            "log_weight_interval":list(map(pack,(lo,hi))),
            "induced_connected_log_interval":list(map(pack,connected)),
            "leading_connected_term":pack(leading),
            "connected_remainder_interval":list(map(pack,remainder)),
            "scope":"one exact SU2 link integration with fixed surrounding staples"}


def verify_integrate(staples,order,bits,certificate):
    try:
        return _same(certificate,integrate(staples,order,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
