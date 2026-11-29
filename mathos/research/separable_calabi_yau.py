"""Explicit separable compact torus Monge-Ampere solutions.

The density path is a product of affine one-coordinate factors.
It is not the affine interpolation of an arbitrary coupled density.
All potentials have zero normalized Haar mean.
"""
from fractions import Fraction as Q
from math import prod
from mathos.research import complex_monge_ampere as ma
from mathos.research.kaehler_symbols import weights
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _data(metric,frequencies,amplitudes,parameter):
    a=weights(metric)
    n=len(a)
    if (type(frequencies) is not list or len(frequencies)!=n
            or any(type(k) is not int or not 1<=k<=64 for k in frequencies)
            or type(amplitudes) is not list or len(amplitudes)!=n):
        raise ValueError("one frequency 1..64 and amplitude per axis required")
    b=list(map(rational,amplitudes))
    t=rational(parameter)
    if not 0<=t<=1 or any(abs(x)>=1 for x in b):
        raise ValueError("parameter in [0,1] and amplitudes strictly between -1 and 1 required")
    return a,frequencies,b,t


def solve(metric,frequencies,amplitudes,parameter=1):
    a,k,b,t=_data(metric,frequencies,amplitudes,parameter)
    n=len(a)
    zero=(0,)*n
    P={}
    rho={zero:Q(1)}
    for i in range(n):
        e=tuple(k[i] if j==i else 0 for j in range(n))
        neg=tuple(-x for x in e)
        if b[i]:
            P[neg]=-4*a[i]*b[i]/k[i]**2
            rho=ma._mul(rho,{zero:Q(1),e:t*b[i]/2,neg:t*b[i]/2})
    rho={e:c for e,c in rho.items() if c}
    if ma._density(a,P,t)!=rho or rho.get(zero)!=1:
        raise ArithmeticError("separable determinant or normalization failed")
    potential={e:t*c for e,c in P.items() if t*c}
    lower=min(1-t*abs(x) for x in b)
    upper=max(1+t*abs(x) for x in b)
    return {"schema":"separable-monge-ampere-continuity/v1",
            "metric":list(map(pack,a)),"frequencies":k[:],
            "amplitudes":list(map(pack,b)),"parameter":pack(t),
            "potential_cosines":ma._record(potential),
            "prescribed_density":ma._record(rho),
            "normalized_volume":pack(1),
            "relative_metric_bounds":[pack(lower),pack(upper)],
            "density_bounds":[pack(prod(1-t*abs(x) for x in b)),
                              pack(prod(1+t*abs(x) for x in b))],
            "potential_sup_bound":pack(sum(abs(c) for c in potential.values())),
            "uniform_path_metric_bounds":[pack(min(1-abs(x) for x in b)),
                                          pack(max(1+abs(x) for x in b))],
            "uniform_path_c0_bound":pack(sum(abs(c) for c in P.values())),
            "exact_solution":True,"general_continuity_method_proved":False}


def verify_solution(metric,frequencies,amplitudes,parameter,c):
    try:
        return _same(c,solve(metric,frequencies,amplitudes,parameter))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def ricci(metric,frequencies,amplitudes,parameter,cosines):
    """Ricci coefficients at specified rational cosine phase values.

    No need to choose a sign of the sine, since the log Hessian is
    diagonal and depends only on its square. Every cosine in [-1,1]
    occurs on the represented circle.
    """
    a,k,b,t=_data(metric,frequencies,amplitudes,parameter)
    if type(cosines) is not list or len(cosines)!=len(a):
        raise ValueError("one rational cosine per axis required")
    z=list(map(rational,cosines))
    if any(abs(c)>1 for c in z):
        raise ValueError("cosine out of range")
    G=[]
    R=[]
    bounds=[]
    for ai,ki,bi,ci in zip(a,k,b,z):
        u=t*bi
        f=1+u*ci
        first_squared=ki**2*u**2*(1-ci**2)
        second=-ki**2*u*ci
        r=(first_squared-second*f)/(4*f*f)
        direct=ki**2*(u*ci+u*u)/(4*f*f)
        if r!=direct:
            raise ArithmeticError("log determinant Hessian identity failed")
        G.append(ai*f)
        R.append(r)
        bounds.append(ki**2*(abs(u)+u*u)/(4*(1-abs(u))**2))
    if any(abs(r)>B for r,B in zip(R,bounds)):
        raise ArithmeticError("Ricci bound failed")
    return {"schema":"separable-kaehler-ricci/v1",
            "solution":solve(metric,frequencies,amplitudes,parameter),
            "cosines":list(map(pack,z)),"metric_diagonal":list(map(pack,G)),
            "ricci_diagonal":list(map(pack,R)),
            "ricci_absolute_bounds":list(map(pack,bounds)),
            "complex_scalar_contraction":pack(sum(r/g for r,g in zip(R,G))),
            "ricci_flat":not any(t*x for x in b),
            "scope":"global separable log determinant formula; pointwise rational phase evaluation"}


def verify_ricci(metric,frequencies,amplitudes,parameter,cosines,c):
    try:
        return _same(c,ricci(metric,frequencies,amplitudes,parameter,cosines))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
