"""Interval integration of finite-time OU quartic Schwinger functions.

Symmetric trapezoidal action, Markov chain Gaussian transition densities,
one-dimensional cell interval propagation and explicit Gaussian tails.
The continuum moment enclosure adds the independent time-cutoff bound.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack,unpack
from mathos.research.theta_gamma import _sqrt
from mathos.research.zeta_li_spectral import _pi
from mathos.research.polynomial_forms import _same
from mathos.research import wick_quartic_cutoff as wc


def _pow(g,x,n):
    if n==0:
        return g.box(1)
    if n%2==0:
        a,b=g.square(x)
        return g.box(a**(n//2),b**(n//2))
    return g.box(x[0]**n,x[1]**n)


def _normal(g,x,var,pi):
    q=g.mul(g.scale_by(pi,2),var)
    root=(_sqrt(g,q[0])[0],_sqrt(g,q[1])[1])
    if root[0]<=0 or var[0]<=0:
        raise ValueError("Gaussian variance unresolved")
    exponent=g.scale_by(g.div(g.square(x),var),Q(-1,2))
    return g.div(g.exp(exponent),root)


def moment(mass,coupling,half_window,subdivisions,insertions,radius=5,bins=24,bits=48):
    m,l,T=wc._data(mass,coupling,half_window)
    R=rational(radius)
    if (type(subdivisions) is not int or not 1<=subdivisions<=8
            or type(bins) is not int or not 4<=bins<=48 or not 1<=R<=12
            or type(bits) is not int or not 24<=bits<=128
            or type(insertions) is not list or len(insertions)>8
            or any(type(i) is not int or not -subdivisions<=i<=subdivisions for i in insertions)):
        raise ValueError("invalid finite mesh, insertion, radius or quadrature budget")
    g=Grid(bits)
    N=subdivisions
    h=T/N
    width=2*R/bins
    cells=[g.box(-R+j*width,-R+(j+1)*width) for j in range(bins)]
    pi=_pi(g)
    r=g.exp(g.box(-m*h))
    var=g.sub(g.box(1),g.square(r))
    initial=[g.scale_by(_normal(g,x,g.box(1),pi),width) for x in cells]
    kernel=[[g.scale_by(_normal(g,g.sub(y,g.mul(r,x)),var,pi),width) for y in cells] for x in cells]
    potential=[g.square(g.sub(g.square(x),g.box(3))) for x in cells]
    def integrate(with_insertions):
        state=initial[:]
        for i in range(-N,N+1):
            w=h/2 if abs(i)==N else h
            degree=insertions.count(i) if with_insertions else 0
            factors=[g.mul(g.exp(g.scale_by(v,-l*w)),_pow(g,x,degree)) for x,v in zip(cells,potential)]
            state=[g.mul(a,b) for a,b in zip(state,factors)]
            if i<N:
                nxt=[]
                for j in range(bins):
                    s=g.box(0)
                    for k in range(bins):
                        s=g.add(s,g.mul(state[k],kernel[k][j]))
                    nxt.append(s)
                state=nxt
        total=g.box(0)
        for a in state:
            total=g.add(total,a)
        return total
    # Reference marginals are standard normals. Chernoff + union bound.
    p=min(Q(1),2*(2*N+1)*g.exp(g.box(-R*R/2))[1])
    c=wc.cutoff(m,l,T,N,len(insertions),bits)
    z=integrate(False)
    lo=max(unpack(c["partition_lower"]),z[0])
    hi=min(Q(1),z[1]+p)
    if not 0<lo<=hi:
        raise ArithmeticError("partition interval inconsistent")
    M=wc._moment(len(insertions))
    tail=_sqrt(g,Q(M)*p)[1]
    cap=_sqrt(g,Q(M))[1]/lo
    if len(insertions)%2:
        num=(Q(0),Q(0))
        discrete=continuum=num
    elif not insertions:
        num=(lo,hi)
        discrete=continuum=(Q(1),Q(1))
    else:
        num=g.widen(integrate(True),tail)
        disc=g.div(num,(lo,hi))
        lower=Q(0) if all(insertions.count(i)%2==0 for i in set(insertions)) else -cap
        discrete=(max(lower,disc[0]),min(cap,disc[1]))
        err=unpack(c["schwinger_moment_error_upper"])
        continuous_cap=_sqrt(g,Q(M))[1]/unpack(c["partition_lower"])
        continuum=(max(Q(0) if lower==0 else -continuous_cap,discrete[0]-err),
                   min(continuous_cap,discrete[1]+err))
        if discrete[0]>discrete[1] or continuum[0]>continuum[1]:
            raise ArithmeticError("Schwinger interval inconsistent")
    return {"schema":"ou-quartic-schwinger-quadrature/v1","insertions":insertions[:],
            "mesh":pack(h),"radius":pack(R),"bins":bins,"bits":bits,
            "partition_interval":list(map(pack,(lo,hi))),
            "gaussian_outside_probability_upper":pack(p),"numerator_tail_upper":pack(tail),
            "discrete_moment_interval":list(map(pack,discrete)),
            "continuum_moment_interval":list(map(pack,continuum)),
            "cutoff_certificate":c,
            "scope":"finite-window one-time-dimensional interacting Schwinger moments; enclosures can be wide"}


def verify_moment(mass,coupling,half_window,subdivisions,insertions,radius,bins,bits,c):
    try:
        return _same(c,moment(mass,coupling,half_window,subdivisions,insertions,radius,bins,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
