"""Positive heat-time layers and spatial localization of the plane GFF.

Smearing convention: translates of the indicator of a centered unit
square, with Lebesgue L1 and L2 norms one. All radii refer to Euclidean
noise localization; spatial decay uses the l1 norm.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid,rational,pack
from mathos.research.polynomial_forms import _same


def mass(mu):
    u=rational(mu)
    if not Q(1,16)<=u<=64:
        raise ValueError("squared mass in [1/16,64] required")
    return u


def constants(mu):
    u=mass(mu)
    return min(Q(1),u)/4,16/u


def layers(mu,first,last,bits=64):
    u=mass(mu)
    if (type(first) is not int or type(last) is not int or
            not -32<=first<=last<=32 or type(bits) is not int or not 24<=bits<=128):
        raise ValueError("ordered heat levels -32..32 and precision 24..128 required")
    g=Grid(bits)
    def power(j):
        return Q(2)**j
    def decay(t):
        return g.exp(g.box(-u*t))
    records=[]
    for j in range(first,last+1):
        a,b=power(j),power(j+1)
        integ=g.scale_by(g.sub(decay(a),decay(b)),1/u)
        records.append({"level":j,"heat_interval":list(map(pack,(a,b))),
                        "covariance_l1_interval":list(map(pack,(max(Q(0),integ[0]),min(b-a,integ[1]))))})
    lo,hi=power(first),power(last+1)
    total=g.scale_by(g.sub(decay(lo),decay(hi)),1/u)
    return {"schema":"plane-positive-heat-layers/v1","mass_squared":pack(u),
            "layers":records,"retained_l1_interval":list(map(pack,(max(Q(0),total[0]),min(1/u,total[1])))),
            "ultraviolet_smeared_variance_tail_upper":pack(lo),
            "infrared_covariance_l1_tail_upper":pack(decay(hi)[1]/u),
            "each_layer_positive_definite":True,"independent_heat_noise_layers":True,
            "finite_range_after_kernel_truncation":True,"full_layers_finite_range":False}


def verify_layers(mu,first,last,bits,c):
    try:
        return _same(c,layers(mu,first,last,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def localization(mu,radius,bits=64):
    u=mass(mu)
    R=rational(radius)
    if not 1<=R<=1000000 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("radius in [1,1000000] and precision 24..128 required")
    alpha,B=constants(u)
    rho=min(Q(1),u)/2
    g=Grid(bits)
    # Full minus truncated covariance is pointwise nonnegative.
    # L1 <= 4/mu exp(-rho R), also after unit-mass smearing.
    delta=min(1/u,4/u*g.exp(g.box(-rho*R))[1])
    weighted=min(B,B*g.exp(g.box(-rho*R/2))[1])
    return {"schema":"plane-heat-localization-l1/v1","radius":pack(R),
            "weighted_decay_exponent":pack(alpha),"weighted_covariance_l1_and_sup_upper":pack(B),
            "unweighted_covariance_l1_and_smeared_sup_error_upper":pack(delta),
            "weighted_smeared_l1_error_upper":pack(weighted),
            "truncated_unsmeared_range":pack(2*R),"truncated_smeared_l1_range":pack(4*R+2),
            "scope":"positive truncated kernels coupled by common heat noise, not a decomposition into independent spatial annuli"}


def verify_localization(mu,radius,bits,c):
    try:
        return _same(c,localization(mu,radius,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
