"""Representation-resolved surface activities and exact small character networks."""
from fractions import Fraction as Q
from mathos.research.analytic_intervals import rational, pack, unpack
from mathos.research.polynomial_forms import _same
from mathos.research import extensive_polymer_rg as kp
from mathos.research import su2_haar_network as hn
from mathos.research import su2_intertwiner_projector as ip


def criterion(dimension,modes,weight=2,mark=2,cutoff=4,label_cutoff=2):
    """Finite normalized character expansion with absolute weighted activity."""
    if type(dimension) is not int or not 2<=dimension<=4:
        raise ValueError("dimension 2..4 required")
    if any(type(k) is not int or k<0 for k in (cutoff,label_cutoff)):
        raise ValueError("nonnegative integer cutoffs required")
    w,b=map(rational,(weight,mark))
    if w<=1 or b<=1:
        raise ValueError("both marking factors must exceed one")
    a={}
    for n,c in modes:
        if type(n) is not int or n<1 or n in a:
            raise ValueError("distinct positive labels required")
        a[n]=rational(c)
    eta=sum(abs(c)*w**n for n,c in a.items())
    if sum(map(abs,a.values()))>=1:
        raise ValueError("positive density requires unweighted norm <1")
    D=4*(2*dimension-3)
    cert=kp.uniform_criterion(D,eta,b)
    h=unpack(cert["anchored_marked_norm_upper"]) if cert["kp_condition_holds"] else None
    return {"schema":"su2-representation-marked-surface-kp/v1",
            "weighted_single_plaquette_norm":pack(eta),
            "unweighted_single_plaquette_norm":pack(sum(map(abs,a.values()))),
            "kp":cert,"plaquette_degree_upper":D,
            "pressure_size_tail_upper":None if h is None else pack(h/b**(cutoff+1)),
            "pressure_total_label_tail_upper":None if h is None else pack(h/w**(label_cutoff+1)),
            "joint_omitted_pressure_upper":None if h is None else pack(h*(b**(-cutoff-1)+w**(-label_cutoff-1))),
            "scope":"finite central character weights, marked cluster series; not interacting representation RG closure"}


def verify_criterion(dimension,modes,weight,mark,cutoff,label_cutoff,certificate):
    try:
        return _same(certificate,criterion(dimension,modes,weight,mark,cutoff,label_cutoff))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def link_selection(labels):
    labels=list(labels)
    m=ip.multiplicities(labels)
    return {"labels":labels,"singlet_multiplicity":m.get(0,0),
            "center_parity_even":sum(labels)%2==0,
            "invariant_possible":m.get(0,0)>0,
            "scope":"necessary local link selection, not sufficient for a nonzero whole network"}


def _plus(A,B,scale=1):
    out=A.copy()
    for k,c in B.items():
        hn._put(out,k,scale*c)
    return out


def _character(word,n):
    # chi_0=1, chi_1=trace; chi_(n+1)=trace*chi_n-chi_(n-1).
    a={():Q(1)}
    if not n:
        return a
    trace=hn._trace(word)
    b=trace
    for _ in range(1,n):
        a,b=b,_plus(hn._multiply(b,trace),a,-1)
    return b

def _integrate_factors(factors):
    from math import prod
    count=sum(map(len,factors))
    while factors:
        supports=[{k//4 for key in A for k in key} for A in factors]
        edges=set().union(*supports)
        if not edges:
            return Q(prod(A.get((),0) for A in factors)),count
        e=min(edges,key=lambda j:(prod(len(A) for A,S in zip(factors,supports) if j in S),j))
        selected=[A for A,S in zip(factors,supports) if e in S]
        factors=[A for A,S in zip(factors,supports) if e not in S]
        while len(selected)>2:
            selected.sort(key=len)
            selected.append(hn._multiply(selected.pop(0),selected.pop(0)))
        C=hn._contract(selected[0],selected[1] if len(selected)==2 else {():1},e)
        count=max(count,len(C))
        if not C:
            return Q(0),count
        factors.append(C)
    return Q(1),count


def network(shape,loops):
    """Exact bounded closed Wilson character network, including adjoint channels."""
    from mathos.research import cubical_z2_gauge as cg
    words=[list(w) for w,n in loops]
    labels=[n for w,n in loops]
    if any(type(n) is not int or not 0<=n<=6 for n in labels) or sum(labels)>8:
        raise ValueError("labels 0..6 and total label <=8 required")
    hn._validate(shape,words)
    reduced,tree=hn._tree_reduce(shape,words)
    _,edges,_=cg.geometry(shape)
    incidences=[[] for _ in edges]
    # Tensor factor per traversal, including repeated traversals.
    for word,n in zip(words,labels):
        for e in word:
            incidences[abs(e)-1].append(n)
    forbidden=[i+1 for i,L in enumerate(incidences) if L and not ip.multiplicities(L).get(0,0)]
    if forbidden:
        val=Q(0)
        terms=0
    else:
        val,terms=_integrate_factors([_character(word,n) for word,n in zip(reduced,labels)])
    norm=1
    for n in labels:
        norm*=n+1
    if abs(val)>norm:
        raise ArithmeticError("character network bound failed")
    return {"schema":"su2-representation-character-network/v1",
            "labels":labels,"tree_gauge_links":tree,"forbidden_links":forbidden,
            "unnormalized_haar_integral":pack(val),"normalized_haar_integral":pack(val/norm),
            "polynomial_terms":terms,
            "scope":"bounded closed character networks evaluated by exact quaternion Haar moments"}


def verify_network(shape,loops,certificate):
    try:
        return _same(certificate,network(shape,loops))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
