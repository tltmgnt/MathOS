"""Gauge-invariant transfer bounds for arbitrary finite simple spatial graphs.

Temporal density is a finite nonnegative normalized-character expansion.
Spatial multiplication is a product of positive closed-loop class weights.
The operator is K^(1/2) D K^(1/2) on the gauge-invariant Haar Hilbert space.
"""
from fractions import Fraction as Q
from collections import deque
from math import prod
from mathos.research.analytic_intervals import rational, pack, Grid
from mathos.research.polynomial_forms import _same


def _modes(modes,positive=False):
    a={}
    for n,c in modes:
        if type(n) is not int or n<1 or n in a:
            raise ValueError("distinct positive highest weights required")
        c=rational(c)
        if positive and c<0:
            raise ValueError("temporal coefficients must be nonnegative for positive transfer")
        a[n]=c
    h=sum(map(abs,a.values()))
    if h>=1:
        raise ValueError("local absolute coefficient sum must be <1")
    return a,h


def _graph(vertices,edges):
    if type(vertices) is not int or vertices<1:
        raise ValueError("positive integer vertex count required")
    adj=[set() for _ in range(vertices)]
    for i,j in edges:
        if (type(i) is not int or type(j) is not int or
                not 0<=i<j<vertices or j in adj[i]):
            raise ValueError("distinct canonical simple graph edges required")
        adj[i].add(j)
        adj[j].add(i)
    return adj


def _girth(adj):
    best=None
    for start in range(len(adj)):
        dist={start:0}
        parent={start:-1}
        queue=deque([start])
        while queue:
            u=queue.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v]=dist[u]+1
                    parent[v]=u
                    queue.append(v)
                elif parent[u]!=v and parent[v]!=u:
                    n=dist[u]+dist[v]+1
                    best=n if best is None else min(best,n)
    return best


def transfer(vertices,edges,temporal_modes,spatial_loops=(),spacing=1):
    """Finite spatial graph, one temporal step, all physical spin networks.

    A spatial factor is (closed vertex walk, [(label, coefficient), ...]).
    Coefficients multiply phi_n=chi_n/(n+1), not chi_n.
    """
    adj=_graph(vertices,edges)
    a,_=_modes(temporal_modes,True)
    scale=rational(spacing)
    if scale<=0:
        raise ValueError("positive temporal spacing required")
    q=max([Q(0)]+[c/(n+1)**2 for n,c in a.items()])
    girth=_girth(adj)
    loads=[]
    for walk,modes in spatial_loops:
        walk=list(walk)
        if (len(walk)<4 or walk[0]!=walk[-1] or
                any(type(v) is not int or not 0<=v<vertices for v in walk) or
                any(v not in adj[u] for u,v in zip(walk,walk[1:]))):
            raise ValueError("spatial factor requires a valid closed graph walk")
        _,h=_modes(modes)
        loads.append(h)
    lo=prod((1-h for h in loads),start=Q(1))
    hi=prod((1+h for h in loads),start=Q(1))
    # A nontrivial invariant spin network has no vertex with exactly
    # one nontrivial incident label; its support contains a cycle.
    k=Q(0) if girth is None else q**girth
    ratio=min(Q(1),hi*k/lo)
    exact=not any(loads)
    return {"schema":"su2-finite-graph-gauge-transfer/v1",
            "graph_girth":girth,"physical_space_constants_only":girth is None,
            "temporal_sector_multipliers":[[n,pack(c/(n+1)**2)] for n,c in sorted(a.items())],
            "max_nontrivial_temporal_multiplier":pack(q),
            "temporal_physical_excited_norm":pack(k),
            "spatial_weight_bounds":[pack(lo),pack(hi)],
            "top_eigenvalue_lower":pack(lo),"second_eigenvalue_upper":pack(hi*k),
            "excited_ratio_upper":pack(ratio),
            "strict_ratio_certified":ratio<1,
            "temporal_only_ratio_exact":exact,
            "energy_gap_lower_from_ratio":pack((1-ratio)/scale),
            "temporal_spacing":pack(scale),
            "positive_transfer":True,"continuum_reflection_positivity_certified":False,
            "physical_continuum_gap_certified":False,
            "scope":"finite spatial graph, finite-character temporal density; energy estimate only for nonzero excited eigenvalues"}


def verify_transfer(vertices,edges,temporal_modes,spatial_loops,spacing,certificate):
    try:
        return _same(certificate,transfer(vertices,edges,temporal_modes,spatial_loops,spacing))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def scaling_diagnostic(spacings,ratio_bounds,target_gap,bits=48):
    """Check supplied normalized excited spectral ratio upper bounds.

    A ratio bound <= exp(-a*m) suffices for gap >=m at that spacing.
    No dynamics or continuum convergence is inferred from this check.
    """
    m=rational(target_gap)
    if m<=0 or len(spacings)!=len(ratio_bounds) or not spacings:
        raise ValueError("positive target and nonempty matched schedules required")
    G=Grid(bits)
    stages=[]
    for a,r in zip(spacings,ratio_bounds):
        a,r=map(rational,(a,r))
        if a<=0 or not 0<=r<=1:
            raise ValueError("positive spacings and ratios in [0,1] required")
        l,h=G.exp(G.box(-a*m))
        stages.append({"spacing":pack(a),"ratio_upper":pack(r),
                       "required_ratio_interval":[pack(l),pack(h)],
                       "target_gap_certified":r<=l,
                       "linear_gap_lower":pack((1-r)/a)})
    return {"schema":"conditional-continuum-gap-scaling/v1","stages":stages,
            "all_supplied_scales_certified":all(s["target_gap_certified"] for s in stages),
            "physical_continuum_limit_certified":False}
