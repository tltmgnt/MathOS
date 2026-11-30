"""Volume-independent KP criteria and exact finite polymer log replay.

Polymers are nonempty connected vertex subsets; compatibility excludes
overlap and adjacent supports. Activities are signed exact rationals.
"""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack
from mathos.research.polynomial_forms import _same


def uniform_criterion(degree, rate, mark=2):
    """Assume |z(P)| <= rate**|P| on graphs of maximum degree <= degree."""
    if type(degree) is not int or degree < 0:
        raise ValueError("nonnegative integer maximum degree required")
    r, b = map(rational, (rate, mark))
    if r < 0 or b <= 1:
        raise ValueError("nonnegative rate and mark > 1 required")
    a = 3*b*r
    ratio = max(1,degree)**2*a
    eta = a/(1-ratio) if ratio < 1 else None
    return {"schema":"uniform-connected-polymer-kp/v1",
            "connected_count_base":max(1,degree)**2,
            "geometric_ratio":pack(ratio),
            "anchored_marked_norm_upper":None if eta is None else pack(eta),
            "kp_condition_holds":eta is not None and (degree+1)*eta <= 1,
            "scope":"all finite graphs with stated maximum degree and activity bound"}


def _graph(n, edges):
    if type(n) is not int or n < 1:
        raise ValueError("positive integer site count required")
    adj = [0]*n
    for i,j in edges:
        if type(i) is not int or type(j) is not int or not 0 <= i < j < n:
            raise ValueError("canonical ordered edges required")
        if adj[i] & (1<<j):
            raise ValueError("duplicate edge")
        adj[i] |= 1<<j
        adj[j] |= 1<<i
    return adj


def _neighbors(mask, adj):
    out = mask
    while mask:
        bit = mask & -mask
        mask ^= bit
        out |= adj[bit.bit_length()-1]
    return out


def _connected(mask, adj):
    seen = mask & -mask
    while True:
        grown = _neighbors(seen, adj) & mask
        if grown == seen:
            return seen == mask
        seen = grown


def _activities(n, adj, activities, mark):
    b = rational(mark)
    if b <= 1:
        raise ValueError("mark > 1 required")
    polys = {}
    loads = [Q(0)]*n
    for sites, value in activities:
        ids = tuple(sites)
        if (not ids or any(type(i) is not int or not 0<=i<n for i in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("nonempty distinct valid support required")
        mask = sum(1<<i for i in ids)
        if mask in polys or not _connected(mask, adj):
            raise ValueError("distinct connected polymer supports required")
        z = rational(value)
        polys[mask] = z
        for i in ids:
            loads[i] += abs(z)*(3*b)**len(ids)
    return b, polys, loads


def criterion(n, edges, activities, mark=2, cutoff=4):
    if type(cutoff) is not int or cutoff < 0:
        raise ValueError("nonnegative integer cutoff required")
    adj = _graph(n,edges)
    b, polys, loads = _activities(n,adj,activities,mark)
    eta = max(loads)
    # Sharper local neighborhood load; counts a polymer at least once.
    kp = max(sum(loads[j] for j in range(n) if ((adj[i]|(1<<i))>>j)&1)
             for i in range(n))
    holds = kp <= 1
    return {"schema":"finite-anchored-polymer-kp/v1",
            "anchored_marked_norm":pack(eta), "max_neighborhood_load":pack(kp),
            "maximum_degree":max(x.bit_count() for x in adj),
            "kp_condition_holds":holds,
            "pressure_log_tail_upper":pack(eta/b**(cutoff+1)) if holds else None,
            "log_partition_tail_upper":pack(sum(loads)/b**(cutoff+1)) if holds else None,
            "cutoff_total_support_size":cutoff,
            "scope":"hard-core connected polymers; no physical continuum activity derivation"}


def replay(n, edges, activities, mark=2, cutoff=4):
    """Independent finite partition recurrence and formal log coefficients."""
    if type(n) is not int or not 1<=n<=14 or type(cutoff) is not int or not 0<=cutoff<=64:
        raise ValueError("finite replay cap: 1..14 vertices and cutoff 0..64")
    c = criterion(n,edges,activities,mark,cutoff)
    adj = _graph(n,edges)
    _, polys, _ = _activities(n,adj,activities,mark)
    table = [[Q(1)]+[Q(0)]*n]
    records = [(p,z,_neighbors(p,adj),p.bit_count()) for p,z in polys.items() if z]
    for s in range(1,1<<n):
        root = s & -s
        row = table[s^root][:]
        for p,z,forbidden,k in records:
            if p&root and p&s == p:
                prev = table[s&~forbidden]
                for j in range(k,n+1):
                    row[j] += z*prev[j-k]
        table.append(row)
    a = table[-1]
    log = [Q(0)]
    for k in range(1,cutoff+1):
        log.append((a[k] if k<=n else Q(0))-
                   sum(Q(j,k)*log[j]*a[k-j] for j in range(1,k) if k-j<=n))
    Z = sum(a)
    if c["kp_condition_holds"] and Z<=0:
        raise ArithmeticError("certified KP partition cannot be nonpositive")
    return {"schema":"finite-connected-polymer-log-replay/v1",
            "criterion":c, "partition":pack(Z),
            "partition_coefficients":list(map(pack,a)),
            "log_coefficients_through_cutoff":list(map(pack,log)),
            "log_partial_sum":pack(sum(log)),
            "scope":"exact finite partition and formal log; tail conditional on KP criterion"}


def verify_replay(n,edges,activities,mark,cutoff,certificate):
    try:
        return _same(certificate,replay(n,edges,activities,mark,cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
