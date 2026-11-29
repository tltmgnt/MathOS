"""Quantitative uniqueness and residual stability for positive torus potentials.

Cofactor divergence cancellation for real Hessians and integration
by parts on a periodic torus supply the exact energy inequality.
This is an L2/H1 estimate in a uniformly positive restricted model,
not a nonlinear existence theorem for arbitrary densities.
"""
from fractions import Fraction as Q
from mathos.research import complex_monge_ampere as ma
from mathos.research.kaehler_symbols import weights
from mathos.research.analytic_intervals import pack
from mathos.research.polynomial_forms import _same


def _fourier(P):
    out={}
    for k,c in P.items():
        ma._put(out,k,c/2)
        ma._put(out,tuple(-x for x in k),c/2)
    return out


def compare(metric,first,second):
    a=weights(metric)
    P,V=ma._potential(a,first),ma._potential(a,second)
    A=ma.certificate(metric,first)
    B=ma.certificate(metric,second)
    delta=max(ma._bound(a,P),ma._bound(a,V))
    beta=(1-delta)**(len(a)-1)
    w=_fourier(ma._add(P,V,-1))
    f=ma._add(ma._density(a,P,Q(1)),ma._density(a,V,Q(1)),-1)
    l2=sum(c*c for c in w.values())
    residual=sum(c*c for c in f.values())
    grad=sum(c*c*sum(Q(x*x)/b for x,b in zip(k,a)) for k,c in w.items())
    energy=-sum(c*f.get(k,0) for k,c in w.items())
    C=4*max(a)/beta
    if energy<beta*grad/4 or l2>max(a)*grad or energy**2>l2*residual or l2>C*C*residual:
        raise ArithmeticError("cofactor energy or residual estimate failed")
    if not residual and w:
        raise ArithmeticError("uniqueness identity failed")
    return {"schema":"periodic-monge-ampere-residual-stability/v1",
            "first":A,"second":B,"difference":ma._record(w),"density_residual":ma._record(f),
            "uniform_cofactor_lower":pack(beta),"negative_residual_pairing":pack(energy),
            "potential_l2_squared":pack(l2),"weighted_gradient_l2_squared":pack(grad),
            "density_residual_l2_squared":pack(residual),"l2_estimate_constant":pack(C),
            "h1_gradient_bound_from_pairing":pack(4*energy/beta),
            "same_density":not f,"same_normalized_potential":not w,
            "scope":"uniform positive cosine potentials, normalized Haar measure, cofactor integration by parts"}


def verify_comparison(metric,first,second,c):
    try:
        return _same(c,compare(metric,first,second))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
