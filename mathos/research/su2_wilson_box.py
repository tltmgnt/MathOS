"""Finite-volume bounds for the full exponential SU(2) Wilson action.

Use the shifted partition Z=E_Haar exp(-beta sum_p (1-tr U_p/2)).
The tree-gauge identity and spherical cap estimate give an explicit
lower bound; disjoint plaquettes give a separate upper bound.
No volume-uniform or weak-coupling continuum theorem is claimed.
"""
from fractions import Fraction as Q
from mathos.research import cubical_z2_gauge as cg
from mathos.research import su2_wilson_heat as wh
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same


def enclosure(shape,beta,cap_radius,defect_threshold,terms=128,bits=64):
    V,E,P=cg.geometry(shape)
    b,g=wh._params(beta,terms,bits)
    d,h=map(rational,(cap_radius,defect_threshold))
    if not 0<d<=1 or not 0<h<=2*len(P):
        raise ValueError("cap radius in (0,1] and defect threshold in (0,2P] required")
    rank=len(E)-len(V)+1
    n=len(P)
    # For unit q, |q-1|<=d implies q0>=1-d^2/2.
    # Haar marginal of q0 is (2/pi)*sqrt(1-q0^2).
    # Integrating over [1-d^2/2,1-d^2/4] gives >= d^3/16.
    cap=d**3/16
    # All non-tree links in this cap imply |U_p-1|<=4d.
    max_defect=min(Q(2),8*d*d)
    def decay(x):
        lo,hi=g.exp(g.box(x))
        return 1/hi,1/lo
    lower=cap**rank*decay(b*n*max_defect)[0]
    # Jensen gives the separate lower bound exp(-b P) because
    # each elementary plaquette has Haar holonomy.
    lower=max(lower,decay(b*n)[0])
    # A greedy edge-disjoint set of plaquettes has independent Haar
    # holonomies. All omitted shifted weights are bounded by one.
    chosen=[]
    used=0
    for i,p in enumerate(P):
        if not used&p[3]:
            chosen.append(i)
            used|=p[3]
    S=wh._bessel_scaled(b,1,terms)
    single_upper=S[1]*decay(b)[1]
    upper=min(Q(1),single_upper**len(chosen))
    if lower>upper:
        raise ArithmeticError("finite Wilson partition bounds disagree")
    probability=min(Q(1),decay(b*h)[1]/lower) if lower else Q(1)
    return {"schema":"su2-full-wilson-box/v1","shape":shape[:],"beta":pack(b),
            "plaquette_count":n,"independent_tree_gauge_links":rank,
            "cap_radius":pack(d),"haar_cap_probability_lower":pack(cap),
            "maximum_cap_plaquette_defect":pack(max_defect),
            "edge_disjoint_plaquettes":chosen,
            "shifted_partition_interval":list(map(pack,(lower,upper))),
            "positive_lower_bound_resolved":lower>0,
            "total_defect_threshold":pack(h),"defect_event_probability_upper":pack(probability),
            "full_exponential_action":True,"spatial_continuum_certified":False,
            "scope":"finite open box; absolute probability bound may be vacuous at large volume"}


def verify_enclosure(shape,beta,cap_radius,defect_threshold,terms,bits,c):
    try:
        return _same(c,enclosure(shape,beta,cap_radius,defect_threshold,terms,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
