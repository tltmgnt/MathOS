"""High-temperature even-bond polymer majorants and thermodynamic pressure."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational,pack,Grid,unpack
from mathos.research.polynomial_forms import _same
from mathos.research import lattice_scalar_cluster as sc


def cluster(bond_rate,minimum_size):
    r=sc.rate(bond_rate)
    if type(minimum_size) is not int or not 1<=minimum_size<=10000:
        raise ValueError("positive minimum size <=10000 required")
    # Bond adjacency (shared vertex) has maximum degree six.
    # Connected size k sets anchored at a bond <=6^(2(k-1)).
    # Even connected nonempty sets have at least 4 bonds.
    # exp(2k)<=9^k. KP with a=|gamma| and extra weight |gamma|.
    q=324*r
    anchored=None if q>=1 else 9*r*q**3/(1-q)
    ok=anchored is not None and 7*anchored<=1
    tail=None if anchored is None else 9*r*q**(max(4,minimum_size)-1)/(1-q)
    return {"schema":"scalar-even-bond-polymer-kp/v1","rate":pack(r),
            "adjacency_degree_upper":6,"minimum_polymer_size":4,
            "geometric_ratio":pack(q),"anchored_weighted_activity_upper":None if anchored is None else pack(anchored),
            "kp_coefficient":None if anchored is None else pack(7*anchored),
            "minimum_tail_size":minimum_size,"weighted_activity_tail_upper":None if tail is None else pack(tail),
            "absolute_log_cluster_convergence_under_KP":ok,
            "scope":"volume-uniform sufficient KP test with exponential size weight, not a continuum expansion"}


def verify_cluster(bond_rate,minimum_size,c):
    try:
        return _same(c,cluster(bond_rate,minimum_size))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def pressure(bond_rate,side,bits=48):
    r=sc.rate(bond_rate)
    if type(side) is not int or not 1<=side<=4 or type(bits) is not int or not 24<=bits<=128:
        raise ValueError("square side 1..4 and precision 24..128 required")
    z=unpack(sc.moment([side,side],r,[])["normalized_partition"])
    g=Grid(bits)
    p=g.scale_by(g.sub(g.log_int(z.numerator),g.log_int(z.denominator)),Q(1,side**2))
    # Tile an arbitrarily large square by side-by-side blocks.
    # Missing bonds per site <=2/side, log weight absolute <=r/(1-r).
    e=2*r/(side*(1-r))
    return {"schema":"scalar-thermodynamic-pressure/v1","rate":pack(r),"side":side,
            "finite_partition":pack(z),"finite_pressure_interval":list(map(pack,p)),
            "boundary_error_upper":pack(e),
            "infinite_pressure_interval":list(map(pack,(max(Q(0),p[0]-e),p[1]+e))),
            "scope":"normalized free-boundary pressure; existence by tiling and negligible remainder strips"}


def verify_pressure(bond_rate,side,bits,c):
    try:
        return _same(c,pressure(bond_rate,side,bits))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
