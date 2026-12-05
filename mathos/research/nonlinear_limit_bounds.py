"""Conditional strong convergence and nonlinear limit certificates.

A pair of functions is assumed to satisfy measure-space hypotheses
specified in each record. The checker computes exact error bounds;
it does not infer these uniform hypotheses from samples.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _nonnegative(*xs):
    out=list(map(rational,xs))
    if any(x<0 for x in out):
        raise ValueError("nonnegative bounds required")
    return out


def uniform_integrability(p,q,moment,threshold,exception_measure):
    """If integral |u|^q <= M, then integral_A |u|^p <=
    K^p measure(A)+M/K^(q-p). Here integers 1<=p<q and K>0.
    """
    if type(p) is not int or type(q) is not int or not 1<=p<q:
        raise ValueError("strict positive integer moment gap required")
    M,K,delta=_nonnegative(moment,threshold,exception_measure)
    if not K:
        raise ValueError("positive truncation threshold required")
    return {"schema":"uniform-integrability/v1","orders":[p,q],
            "moment_bound":pack(M),"threshold":pack(K),"exception_measure":pack(delta),
            "bounded_part":pack(K**p*delta),"tail_part":pack(M/K**(q-p)),
            "integral_upper":pack(K**p*delta+M/K**(q-p))}


def verify_uniform(p,q,moment,threshold,exception_measure,c):
    try:
        return _same(c,uniform_integrability(p,q,moment,threshold,exception_measure))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def vitali(p,q,moment,domain_measure,epsilon):
    """Quantitative sufficient modulus for Lp convergence from convergence
    in measure and a uniform Lq moment bound on the DIFFERENCE u-v.
    Given measure{|u-v|>eta} <= delta, the squared/pth error bound
    is < epsilon^p. The user must prove the measure assumption.
    """
    if type(p) is not int or type(q) is not int or not 1<=p<q:
        raise ValueError("strict positive integer moment gap required")
    M,V,e=_nonnegative(moment,domain_measure,epsilon)
    if not e:
        raise ValueError("positive norm tolerance required")
    # Rational conservative choice: V eta^p <= e^p/4.
    eta=e/(4*max(Fraction(1),V))
    K=max(Fraction(1),eta,4*M/e**p)
    delta=e**p/(4*K**p)
    w=uniform_integrability(p,q,M,K,delta)
    from mathos.research.analytic_intervals import unpack
    bound=V*eta**p+unpack(w["integral_upper"])
    if bound>=e**p:
        raise ArithmeticError("Vitali tolerance not met")
    return {"schema":"conditional-vitali-modulus/v1","orders":[p,q],
            "domain_measure":pack(V),"epsilon":pack(e),"moment_bound_on_difference":pack(M),
            "measure_threshold":pack(eta),"maximum_exception_measure":pack(delta),
            "uniform_integrability":w,"lp_error_power_upper":pack(bound)}


def verify_vitali(p,q,moment,domain_measure,epsilon,c):
    try:
        return _same(c,vitali(p,q,moment,domain_measure,epsilon))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def power_limit(power,norm_bound,error):
    """If ||u||_p,||v||_p<=B and ||u-v||_p<=e, then
    ||u^p-v^p||_1 <= p B^(p-1)e for integer p>=1 (real functions).
    By factorization and generalized Holder, including signed inputs.
    """
    if type(power) is not int or power<1:
        raise ValueError("positive integer power required")
    B,e=_nonnegative(norm_bound,error)
    return {"schema":"nonlinear-power-limit/v1","power":power,
            "norm_bound":pack(B),"error_bound":pack(e),
            "l1_power_error":pack(power*B**(power-1)*e)}


def verify_power(power,norm_bound,error,c):
    try:
        return _same(c,power_limit(power,norm_bound,error))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def critical_excess(energy,threshold,scale,exponent):
    """A conditional scale-invariant smallness gate, NOT epsilon regularity.
    Given an integrated energy E and scaling normalization r^-exponent,
    compare exactly to an externally supplied theorem threshold.
    No regularity conclusion is produced.
    """
    E,eps,r=_nonnegative(energy,threshold,scale)
    if not eps or not r or type(exponent) is not int:
        raise ValueError("positive threshold and scale, integer exponent required")
    normalized=E/r**exponent
    return {"schema":"critical-smallness-gate/v1","energy":pack(E),
            "threshold":pack(eps),"scale":pack(r),"exponent":exponent,
            "normalized_energy":pack(normalized),
            "strictly_below_threshold":normalized<eps,
            "regularity_certified":False}


def verify_excess(energy,threshold,scale,exponent,c):
    try:
        return _same(c,critical_excess(energy,threshold,scale,exponent))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
