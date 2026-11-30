"""Scalar shifted Wick quartic: exact Gevrey bounds and Borel continuation."""
from fractions import Fraction as Q
from math import factorial,prod,comb
from mathos.research.analytic_intervals import rational,pack,Grid
from mathos.research.theta_gamma import _sqrt
from mathos.research.zeta_li_spectral import _pi
from mathos.research.polynomial_forms import _same


def _moment(v,n):
    return sum((comb(2*n,k)*(-3*v)**(2*n-k)*prod(range(1,2*k,2))*v**k
                for k in range(2*n+1)),Q(0))


def gevrey(variance,coupling,order):
    v,l=map(rational,(variance,coupling))
    if v<=0 or l<0 or type(order) is not int or not 1<=order<=128:
        raise ValueError("positive variance, nonnegative coupling, order 1..128 required")
    A=64*v*v
    n=order
    m=_moment(v,n)
    bound=A**n*factorial(n)**2
    if not 0<=m<=bound:
        raise ArithmeticError("Gevrey majorant failed")
    partial=sum(((-l)**j*_moment(v,j)/factorial(j) for j in range(n)),Q(0))
    err=l**n*m/factorial(n)
    return {"schema":"scalar-quartic-gevrey/v1","order":n,"variance":pack(v),
            "moment":pack(m),"moment_upper":pack(bound),"gevrey_constant":pack(A),
            "borel_disk_radius_lower":pack(1/A),"partial_sum":pack(partial),
            "positive_coupling_remainder_upper":pack(err),
            "partition_interval":list(map(pack,(max(Q(0),partial-err),min(Q(1),partial+err)))),
            "borel_laplace_identity_positive_axis":True,
            "scope":"one Gaussian variable, shifted Wick potential (X^2-3v)^2"}


def verify_gevrey(variance,coupling,order,c):
    try:
        return _same(c,gevrey(variance,coupling,order))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _bessel(z,n):
    # J0(2 sqrt(z)) as angular cosine average. The global Taylor
    # remainder after n terms is <= z^n/(n!)^2, for z>=0.
    term=Q(1)
    total=Q(0)
    for j in range(n):
        total+=term
        term*=-z/Q((j+1)**2)
    e=abs(term)
    return max(Q(-1),total-e),min(Q(1),total+e)


def quadrature(variance,parameter,radius,bins,order=64,bits=64,kind="borel"):
    v,s,R=map(rational,(variance,parameter,radius))
    if not Q(1,16)<=v<=16 or not 0<=s<=16 or not 1<=R<=16:
        raise ValueError("variance, parameter or radius outside supported bounds")
    if (type(bins) is not int or not 1<=bins<=256 or type(order) is not int or not 1<=order<=128
            or type(bits) is not int or not 32<=bits<=128 or kind not in ("borel","partition")):
        raise ValueError("invalid quadrature settings")
    g=Grid(bits)
    p=g.scale_by(_pi(g),2*v)
    norm=g.div(g.box(1),(_sqrt(g,p[0])[0],_sqrt(g,p[1])[1]))
    h=R/bins
    total=g.box(0)
    for i in range(bins):
        a,b=i*h,(i+1)*h
        mid=(a+b)/2
        density=g.mul(norm,g.exp(g.box(-b*b/(2*v),-a*a/(2*v))))
        if kind=="borel":
            lo,hi=_bessel(s*(mid*mid-3*v)**2,order)
            # angular cosine Lipschitz: |J0(2sqrt(s)|x^2-3v|)
            # - J0 at midpoint| <= 4 sqrt(s) R |x-mid|.
            e=2*max(Q(1),s)*R*h if s else Q(0)
            f=g.box(max(Q(-1),lo-e),min(Q(1),hi+e))
        else:
            V=g.square(g.box(a*a-3*v,b*b-3*v))
            f=g.exp(g.scale_by(V,-s))
        total=g.add(total,g.scale_by(g.mul(density,f),2*h))
    tail=min(Q(1),2*g.exp(g.box(-R*R/(2*v)))[1])
    lo=max(Q(-1) if kind=="borel" else Q(0),total[0]-(tail if kind=="borel" else 0))
    hi=min(Q(1),total[1]+tail)
    if lo>hi:
        raise ArithmeticError("quadrature enclosure failed")
    return {"schema":"scalar-quartic-borel-quadrature/v1","kind":kind,
            "variance":pack(v),"parameter":pack(s),"radius":pack(R),"bins":bins,"order":order,
            "interval":list(map(pack,(lo,hi))),"gaussian_tail_upper":pack(tail),
            "scope":"positive-axis Borel transform or direct shifted-quartic partition; no field-theory summability"}


def verify_quadrature(variance,parameter,radius,bins,order,bits,kind,c):
    try:
        return _same(c,quadrature(variance,parameter,radius,bins,order,bits,kind))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def laplace(variance,coupling,time_cutoff,time_bins,radius,bins,order=64,bits=64):
    v,l,T=map(rational,(variance,coupling,time_cutoff))
    if not 1<=T<=16 or l<0 or l*T>16 or type(time_bins) is not int or not 1<=time_bins<=32:
        raise ValueError("bounded time grid and positive-axis parameter required")
    if type(bins) is not int or not 1<=bins<=128:
        raise ValueError("Laplace quadrature spatial bins 1..128 required")
    from mathos.research.analytic_intervals import unpack
    if not Q(1,16)<=v<=16 or type(bits) is not int or not 32<=bits<=128:
        raise ValueError("invalid variance or precision")
    g=Grid(bits)
    h=T/time_bins
    total=g.box(0)
    # Angular cosine derivative bound |d J0(2 sqrt(z))/dz|<=1.
    # Therefore B(s) is globally Lipschitz with constant E V=6v^2.
    for i in range(time_bins):
        a,b=i*h,(i+1)*h
        c=quadrature(v,l*(a+b)/2,radius,bins,order,bits,"borel")
        lo,hi=map(unpack,c["interval"])
        e=3*v*v*l*h
        interval=g.box(max(Q(-1),lo-e),min(Q(1),hi+e))
        weight=g.sub(g.exp(g.box(-a)),g.exp(g.box(-b)))
        weight=max(Q(0),weight[0]),weight[1]
        total=g.add(total,g.mul(interval,weight))
    tail=g.exp(g.box(-T))[1]
    # Independently integrate the original positive partition.
    direct=quadrature(v,l,radius,bins,order,bits,"partition")
    dlo,dhi=map(unpack,direct["interval"])
    blo,bhi=max(Q(0),total[0]-tail),min(Q(1),total[1]+tail)
    lo,hi=max(blo,dlo),min(bhi,dhi)
    if lo>hi:
        raise ArithmeticError("Borel-Laplace and direct partition intervals disagree")
    return {"schema":"scalar-quartic-borel-laplace/v1",
            "variance":pack(v),"coupling":pack(l),"time_cutoff":pack(T),"time_bins":time_bins,
            "laplace_interval":list(map(pack,(blo,bhi))),
            "direct_interval":direct["interval"],"intersection":list(map(pack,(lo,hi))),
            "laplace_tail_upper":pack(tail),"scope":"scalar positive-axis Borel sum and independent direct quadrature"}


def verify_laplace(variance,coupling,time_cutoff,time_bins,radius,bins,order,bits,c):
    try:
        return _same(c,laplace(variance,coupling,time_cutoff,time_bins,radius,bins,order,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
