"""A priori estimates for the one-variable torus Kähler-Ricci flow.

u_t = D (log u)_xx, D=1/(4a), on a circle of period 2*pi.
The estimates are conditional on smooth positive evolution; no general
parabolic existence theorem or numerical solution is inferred.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.theta_gamma import _sqrt
from mathos.research.polynomial_forms import _same
from mathos.research.complex_monge_ampere import _potential


def _initial(scale,rows):
    a=rational(scale)
    if a<=0:
        raise ValueError("positive background coefficient required")
    P=_potential([a],rows)
    B=sum(map(abs,P.values()),Q(0))
    if B>=1:
        raise ValueError("strict positive initial density budget required")
    return a,P,1-B,1+B


def estimates(scale,rows,time,radius=1,bits=48):
    a,P,m,M=_initial(scale,rows)
    t,r=map(rational,(time,radius))
    if t<0 or not 0<r<=1 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("nonnegative time, radius in (0,1], precision 24..128 required")
    g=Grid(bits)
    D=1/(4*a)
    E=sum((c*c/2 for c in P.values()),Q(0))
    initial_derivative=sum((abs(k[0]*c) for k,c in P.items()),Q(0))
    log_gradient=initial_derivative/m
    lipschitz=M*log_gradient
    decay=g.exp(g.box(-2*D*t/M))[1]
    upper=E*decay
    sup=min(M-1,lipschitz*r+_sqrt(g,4*upper/r)[1])
    return {"schema":"torus-log-diffusion-estimates/v1","background":pack(a),
            "initial_cosines":[[list(k),pack(c)] for k,c in sorted(P.items())],
            "time":pack(t),"diffusivity":pack(D),"density_bounds":[pack(m),pack(M)],
            "initial_l2_squared":pack(E),"l2_squared_upper":pack(upper),
            "log_gradient_upper":pack(log_gradient),"density_lipschitz_upper":pack(lipschitz),
            "averaging_radius":pack(r),"uniform_distance_to_flat_upper":pack(sup),
            "integrated_weighted_gradient_upper":pack(E/(2*D)),
            "scope":"a priori smooth positive periodic log diffusion; conditional on existence"}


def verify_estimates(scale,rows,time,radius,bits,c):
    try:
        return _same(c,estimates(scale,rows,time,radius,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def stability(scale,first,second):
    a,P,m,M=_initial(scale,first)
    _,V,n,N=_initial(scale,second)
    lo,hi=min(m,n),max(M,N)
    D=1/(4*a)
    w={k:P.get(k,0)-V.get(k,0) for k in P.keys()|V.keys()}
    H=sum((c*c/(2*k[0]**2) for k,c in w.items()),Q(0))
    E=sum((c*c/2 for c in w.values()),Q(0))
    if H>E:
        raise ArithmeticError("Fourier H^-1 bound failed")
    return {"schema":"torus-log-diffusion-hminus1/v1","background":pack(a),
            "density_bounds":[pack(lo),pack(hi)],"initial_hminus1_squared":pack(H),
            "initial_l2_squared":pack(E),"all_time_hminus1_squared_upper":pack(H),
            "integrated_l2_squared_upper":pack(H*hi/(2*D)),
            "uniqueness_for_same_initial_data":not H,
            "scope":"two smooth solutions of equal mean; monotonicity of log and inverse circle Laplacian"}


def verify_stability(scale,first,second,c):
    try:
        return _same(c,stability(scale,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
