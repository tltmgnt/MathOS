"""Strong-coupling surface polymer bounds for positive SU(2) weights.

W_p=1+t tr(U_p)/2, |t|<1; reference is independent normalized Haar.
Bounds apply to finite open hypercubic boxes in dimensions 2..4.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack, unpack, Grid
from mathos.research.polynomial_forms import _same
from mathos.research import extensive_polymer_rg as kp


def criterion(dimension, rate, mark=2, cutoff=4):
    if type(dimension) is not int or not 2<=dimension<=4:
        raise ValueError("dimension 2..4 required")
    t,b = map(rational,(rate,mark))
    if not 0<=t<1 or b<=1 or type(cutoff) is not int or cutoff<0:
        raise ValueError("rate in [0,1), mark>1, nonnegative integer cutoff required")
    incidence = 2*(dimension-1)
    D = 4*(incidence-1)
    c = kp.uniform_criterion(D,t,b)
    holds = c["kp_condition_holds"]
    eta = unpack(c["anchored_marked_norm_upper"]) if holds else None
    return {"schema":"su2-cubical-surface-kp/v1",
            "dimension":dimension,"normalized_trace_rate":pack(t),
            "plaquettes_per_link_upper":incidence,"plaquette_adjacency_degree_upper":D,
            "uniform_rate_cap":pack(1/(3*b*(D*D+D+1))),
            "surface_activity_bound_base":pack(t),
            "kp":c,"pressure_tail_per_plaquette_upper":None if eta is None else pack(eta/b**(cutoff+1)),
            "cutoff_total_surface_size":cutoff,
            "scope":"truncated fundamental character action, not weak-coupling Wilson continuum"}


def verify_criterion(dimension,rate,mark,cutoff,certificate):
    try:
        return _same(certificate,criterion(dimension,rate,mark,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def rectangle_bound(dimension, rate, sides, mark=2, bits=48):
    """Normalized fundamental Wilson rectangle bound in any containing open box."""
    a,c = sides
    if any(type(x) is not int or x<1 for x in (a,c)):
        raise ValueError("positive integer rectangle side lengths required")
    b = rational(mark)
    cert = criterion(dimension,rate,b)
    if not cert["kp"]["kp_condition_holds"]:
        raise ValueError("surface KP condition not certified")
    eta = unpack(cert["kp"]["anchored_marked_norm_upper"])
    perimeter = 2*(a+c)
    area = a*c
    M = perimeter*cert["plaquettes_per_link_upper"]
    # The exact normalized Wilson trace has absolute value <=1.
    # Cluster ratio and source-component sum each cost exp(M eta).
    # Use a bounded exponent enclosure before comparing to the trivial bound.
    G = Grid(bits)
    if eta==0:
        upper=Q(0)
    elif 2*M*eta>=area*(b-1):
        upper=Q(1)
    else:
        upper=min(Q(1),G.exp(G.box(2*M*eta))[1]/b**area)
    return {"schema":"su2-strong-coupling-rectangle-bound/v1",
            "area_lower":area,"perimeter":perimeter,"source_neighborhood_upper":M,
            "perimeter_exponent_upper":pack(2*M*eta),"area_mark":pack(b),
            "absolute_normalized_wilson_expectation_upper":pack(upper),
            "kp_certificate":cert,"physical_mass_gap_certified":False,
            "scope":"uniform finite-box strong-coupling rectangle bound with perimeter prefactor"}


def verify_rectangle(dimension,rate,sides,mark,bits,certificate):
    try:
        return _same(certificate,rectangle_bound(dimension,rate,sides,mark,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
