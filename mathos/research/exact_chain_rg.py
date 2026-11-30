"""Exact chain reblocking and a separate bounded-interaction field regulator."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import Grid, rational, pack
from mathos.research.polynomial_forms import _same


def _anchor(bonds, w):
    return max((abs(a)+abs(b))*w*w for a,b in zip([Q(0)]+bonds,bonds+[Q(0)]))


def chain_flow(bonds, depth, weight=2):
    """Open zero-field Ising chain, weight prod_i(1+t_i s_i s_(i+1)).

    Average alternate spins against uniform probability. Pair adjacent
    bonds; require an even bond count at every requested stage.
    """
    t = list(map(rational,bonds))
    w = rational(weight)
    if not t or max(map(abs,t))>=1 or w<1:
        raise ValueError("nonempty bonds with |t|<1 and weight>=1 required")
    if type(depth) is not int or depth<0:
        raise ValueError("nonnegative integer depth required")
    initial = _anchor(t,w)
    rows = []
    for _ in range(depth):
        if len(t)%2:
            raise ValueError("each requested stage requires an even bond count")
        q = max(map(abs,t))
        old = _anchor(t,w)
        t = [a*b for a,b in zip(t[::2],t[1::2])]
        new = _anchor(t,w)
        if new>q*old:
            raise ArithmeticError("anchored contraction failed")
        rows.append({"bonds":list(map(pack,t)),
                     "max_bond":pack(max(map(abs,t))),
                     "anchored_edge_norm":pack(new),
                     "one_step_contraction_upper":pack(q),
                     "normalized_partition":pack(1)})
    return {"schema":"open-ising-chain-exact-rg/v1","initial_anchored_edge_norm":pack(initial),
            "stages":rows,"zero_field_preserved":True,
            "scope":"open one-dimensional zero-field chain, no higher-dimensional closure"}


def verify_chain(bonds,depth,weight,certificate):
    try:
        return _same(certificate,chain_flow(bonds,depth,weight))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def field_regulator(margin, degree, bond_bound, radius, bits=48):
    """Single-site tails for even strongly convex onsite laws and bounded pair actions."""
    m,J,R = map(rational,(margin,bond_bound,radius))
    if m<=0 or J<0 or R<0 or type(degree) is not int or degree<0:
        raise ValueError("positive margin, nonnegative degree, bond bound and radius required")
    G = Grid(bits)
    exponent = 2*degree*J-m*R*R/2
    upper = min(Q(1),2*G.exp(G.box(exponent))[1])
    return {"schema":"bounded-pair-unbounded-field-regulator/v1",
            "conditional_density_ratio_exponent":pack(2*degree*J),
            "tail_exponent":pack(exponent),"coordinate_tail_upper":pack(upper),
            "scope":"any finite graph, bounded pair action, even m-convex single-site reference; not an RG regulator propagation theorem"}
