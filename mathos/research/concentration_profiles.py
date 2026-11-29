"""Exact concentration-compactness benchmarks for positive interval measures.

All measures on R have fixed total mass. These are explicit sequences,
not a classifier for arbitrary bounded measure sequences. Weak limits
are specified against bounded Lipschitz tests or compactly supported
tests, with the distinction stated in each certificate.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def _index(n):
    if type(n) is not int or n<1:
        raise ValueError("positive sequence index required")
    return n


def _positive(x):
    x=rational(x)
    if x<=0:
        raise ValueError("positive quantity required")
    return x


def _interval(m,c,r):
    return {"mass":pack(m),"left":pack(c-r),"right":pack(c+r),
            "density":pack(m/(2*r))}


def alternatives(mass,radius,n,test_radius):
    """Three explicit Lions alternatives with common fixed mass.

    Tight: uniform on [-r/n,r/n].
    Vanishing: uniform on [-nr,nr].
    Dichotomy: equal masses on intervals of radius r centered at
    +/- (n+1)r. Separation and concentration-function bounds are exact.
    For the dichotomy, any ball of radius R<nr meets at most one interval.
    """
    M,r=_positive(mass),_positive(radius)
    n=_index(n)
    R=rational(test_radius)
    if R<0:
        raise ValueError("nonnegative test radius required")
    return {"schema":"interval-concentration-alternatives/v1",
            "mass":pack(M),"radius":pack(r),"index":n,"test_radius":pack(R),
            "tight":{"interval":_interval(M,0,r/n),
                     "concentration_function":pack(M*min(1,R*n/r))},
            "vanishing":{"interval":_interval(M,0,r*n),
                         "concentration_function":pack(M*min(1,R/(r*n)))},
            "dichotomy":{"intervals":[_interval(M/2,-(n+1)*r,r),
                                      _interval(M/2,(n+1)*r,r)],
                         "support_gap":pack(2*n*r),
                         "one_cluster_bound":pack(M/2) if R<n*r else None,
                         "half_mass_radius":pack(r)}}


def verify_alternatives(mass,radius,n,test_radius,c):
    try:
        return _same(c,alternatives(mass,radius,n,test_radius))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def atomic_limit(profiles,n,lip):
    """Sum of shrinking positive intervals -> finite atomic measure.

    Each profile [center,mass,radius] contributes uniform density on
    center +/- radius/n. Overlap is allowed: this is a sum of measures,
    not a sum of square roots. Bounded Lipschitz test error <=
    L sum mass*radius/(2*n), by exact mean absolute displacement.
    """
    n=_index(n)
    L=rational(lip)
    if L<0 or type(profiles) is not list:
        raise ValueError("nonnegative Lipschitz bound and profile list required")
    atoms={}
    intervals=[]
    error=Fraction(0)
    for p in profiles:
        if type(p) is not list or len(p)!=3:
            raise ValueError("profile must be [center,mass,radius]")
        a=rational(p[0])
        m,r=_positive(p[1]),_positive(p[2])
        atoms[a]=atoms.get(a,Fraction(0))+m
        intervals.append(_interval(m,a,r/n))
        error+=L*m*r/(2*n)
    return {"schema":"interval-atomic-limit/v1","index":n,"lip":pack(L),
            "intervals":intervals,"atoms":[[pack(a),pack(m)] for a,m in sorted(atoms.items())],
            "mass":pack(sum(atoms.values(),Fraction(0))),"test_error":pack(error)}


def verify_atomic(profiles,n,lip,c):
    try:
        return _same(c,atomic_limit(profiles,n,lip))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def defect_sequence(n):
    """u_n=n 1_[0,1/n^2], on R. Weak L2 limit zero, norm exactly 1.

    For every L2 test, Cauchy-Schwarz bounds the pairing by its L2 norm
    on the shrinking support, tending to zero by absolute continuity.
    Squared measures converge to delta_0. For bounded Lipschitz tests
    the error is at most L/(2 n^2), not inferred from finite samples.
    """
    n=_index(n)
    return {"schema":"l2-concentration-defect/v1","index":n,
            "support_length":pack(Fraction(1,n*n)),"amplitude":pack(n),
            "l1_norm":pack(Fraction(1,n)),"l2_norm_squared":pack(1),
            "weak_l2_limit":0,"strong_l2":False,
            "squared_measure_limit":[[pack(0),pack(1)]],
            "unit_lipschitz_error":pack(Fraction(1,2*n*n))}


def verify_defect(n,c):
    try:
        return _same(c,defect_sequence(n))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
