"""Volume-uniform strong-coupling sufficient bounds for compact gauge weights.

Open rectangular d-dimensional lattice, independent normalized link
Haar reference measure, plaquette factors w=1+f with |f|<=B<1.
The Kotecky-Preiss theorem and Dobrushin comparison theorem are
explicit mathematical dependencies, not newly formalized here.
No weak-coupling or continuum physical gap is inferred.
"""
from fractions import Fraction
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import compact_haar_characters as hc


def _degree(d):
    if type(d) is not int or d<2:
        raise ValueError("dimension at least two required")
    # Each edge belongs to at most 2(d-1) plaquettes;
    # each plaquette has four edges.
    return 4*(2*(d-1)-1)


def cluster(n,d,rows):
    """Connected plaquette polymers, incompatible if sharing an edge
    or a plaquette. Activities are Haar integrals of products of f.
    The bound |activity(gamma)|<=B^|gamma| holds in every volume.
    Connected size-k sets anchored at p number <= D^(2(k-1))
    by injective deterministic depth-first walks in the adjacency graph.
    Use exp(k)<=3^k in the KP test with a(gamma)=|gamma|.
    """
    D=_degree(d)
    _,B=hc._density(n,rows)
    q=3*D*D*B
    anchored=3*B/(1-q) if q<1 else None
    kp=(D+1)*anchored if anchored is not None else None
    ok=kp is not None and kp<=1
    return {"schema":"compact-gauge-kp-majorant/v1","group":n,"dimension":d,
            "density":hc.density(n,rows),"adjacency_degree_upper":D,
            "envelope":pack(B),"geometric_ratio":pack(q),
            "anchored_weighted_activity_upper":pack(anchored) if anchored is not None else None,
            "kp_coefficient":pack(kp) if kp is not None else None,
            "status":"absolute_cluster_convergence_under_KP" if ok else "inconclusive",
            "scope":"strong-coupling plaquette polymer partition expansion, uniform in open finite volume"}


def verify_cluster(n,d,rows,c):
    try:
        return _same(c,cluster(n,d,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def activity_tail(n,d,rows,minimum_size):
    """Bound the sum of |activity| exp(size) of anchored polymers
    of size >=K, uniformly over finite open boxes.
    """
    if type(minimum_size) is not int or minimum_size<1:
        raise ValueError("positive minimum size required")
    w=cluster(n,d,rows)
    _,B=hc._density(n,rows)
    q=3*_degree(d)**2*B
    if q>=1:
        raise ValueError("geometric bound not summable")
    return {"schema":"compact-gauge-activity-tail/v1","cluster":w,
            "minimum_size":minimum_size,"tail_upper":pack(3*B*q**(minimum_size-1)/(1-q))}


def verify_tail(n,d,rows,minimum_size,c):
    try:
        return _same(c,activity_tail(n,d,rows,minimum_size))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def comparison(n,d,rows):
    """Bound Dobrushin influence row sum for single-link Gibbs kernels.

    When another link changes, at most the shared plaquette factors
    change. Comparing each change to the common base measure gives
    TV <= 2B/(1-B) (half-L1 convention). Sum multiplicities over at
    most 2(d-1) plaquettes, each with three other links.
    """
    _degree(d)
    _,B=hc._density(n,rows)
    alpha=12*(d-1)*B/(1-B)
    return {"schema":"compact-gauge-dobrushin/v1","group":n,"dimension":d,
            "density":hc.density(n,rows),"row_sum_upper":pack(alpha),
            "status":"strict_dobrushin_contraction" if alpha<1 else "inconclusive",
            "scope":"single-link conditional kernels, strong coupling only"}


def verify_comparison(n,d,rows,c):
    try:
        return _same(c,comparison(n,d,rows))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def correlation_bound(n,d,rows,support_size,distance,first_oscillation,second_oscillation):
    """For bounded real observables with disjoint link supports A,B,
    distance is shortest graph distance in link adjacency (share a
    plaquette). Conditional comparison and oscillation control give
    |Cov(F,G)| <= osc(F) osc(G) |A| alpha^distance/(1-alpha).
    Actual supports/distance are hypotheses, not checked geometry.
    """
    if type(support_size) is not int or support_size<1 or type(distance) is not int or distance<1:
        raise ValueError("positive support size and separation required")
    a,b=map(rational,(first_oscillation,second_oscillation))
    if min(a,b)<0:
        raise ValueError("nonnegative oscillations required")
    w=comparison(n,d,rows)
    _,B=hc._density(n,rows)
    alpha=12*(d-1)*B/(1-B)
    if alpha>=1:
        raise ValueError("strict Dobrushin bound required")
    upper=min(a*b,a*b*support_size*alpha**distance/(1-alpha))
    return {"schema":"compact-gauge-correlation-bound/v1","comparison":w,
            "first_support_size":support_size,"graph_distance_lower":distance,
            "oscillations":[pack(a),pack(b)],"covariance_absolute_upper":pack(upper),
            "actual_support_hypotheses_verified":False,
            "physical_continuum_gap_certified":False}


def verify_correlation(n,d,rows,support_size,distance,first_oscillation,second_oscillation,c):
    try:
        return _same(c,correlation_bound(n,d,rows,support_size,distance,first_oscillation,second_oscillation))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
