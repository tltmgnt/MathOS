"""Characteristic-dependent degree separation for toroidal Tseitin CNFs.

The odd-characteristic obstruction is a succinct, family-specific
certificate of the premises of the signed-cut subspace argument.
It does not enumerate all bounded-degree monomials.
"""
from collections import deque
from itertools import product
from .pnp_growing_width import family,torus,certificate as torus_certificate,verify as verify_torus
from remetheon.research.pnp_structural_kernel import validate
from remetheon.research.pnp_unified_portfolio import fingerprint

FIELDS=(3,5)
SCHEMA="mathos-pnp-characteristic/1"


def _mask(vs):
    return sum(1<<(i-1) for i in vs)


def _params(s,degree,field):
    if type(s) is not int or not 5<=s<=16:
        raise ValueError("side outside characteristic suite")
    if type(degree) is not int or not 4<=degree<s:
        raise ValueError("need initial width <= degree < side")
    if type(field) is not int or field not in FIELDS:
        raise ValueError("unsupported odd prime")


def signed_relation(s,rows,a,c,degree,b):
    """On-demand signed relation between two low-degree character monomials.

    Return None if their symmetric difference is not a cut; otherwise
    return the sign and canonical small vertex support. The balance
    premise ensures the small support exists and is unique.
    """
    _params(s,degree,3)
    edges=torus(s)
    n=len(edges)
    if len(rows)!=s*s or any(type(x) is not int or not 0<=x<1<<n
                             or x.bit_count()>degree for x in (a,c)):
        raise ValueError("invalid character query")
    diff=a^c
    graph=[[] for _ in rows]
    for i,(u,v) in enumerate(edges):
        b.tick()
        bit=(diff>>i)&1
        graph[u].append((v,bit))
        graph[v].append((u,bit))
    labels=[None]*len(rows)
    labels[0]=0
    todo=deque([0])
    while todo:
        u=todo.popleft()
        for v,bit in graph[u]:
            b.tick()
            target=labels[u]^bit
            if labels[v] is None:
                labels[v]=target
                todo.append(v)
            elif labels[v]!=target:
                return None
    if any(x is None for x in labels):
        raise ValueError("disconnected graph")
    U=[i for i,x in enumerate(labels) if x]
    if 3*len(U)>len(rows):
        U=[i for i,x in enumerate(labels) if not x]
    if 3*len(U)>len(rows):
        raise ValueError("balanced cut contradicts degree premise")
    sign=(-1)**(sum(rows[i][1] for i in U)%2)
    return {"support":U,"sign":sign}


def _binary_sum(f,b):
    """Independent GF(2) coefficient expansion, raw original labels."""
    acc=set()
    for c in f:
        terms={0}
        for x in c:
            out=set()
            v=1<<(abs(x)-1)
            for t in terms:
                b.tick()
                if x>0:
                    out.symmetric_difference_update((t,))
                out.symmetric_difference_update((t|v,))
            terms=out
        acc.symmetric_difference_update(terms)
    return sorted(acc)


def _local_pair_checks(f,rows,field,b):
    """Check character coefficients pair under S -> S symmetric-diff scope.

    In the signed-cut subspace, y_Sigma equals sigma_v, hence the
    pair's weighted coefficient sum must vanish in the odd field.
    """
    scope_to_charge={tuple(vs):rhs for vs,rhs in rows}
    pairs=0
    for c in f:
        scope=tuple(sorted(abs(x) for x in c))
        rhs=scope_to_charge[scope]
        sigma=(-1)**rhs
        signs={abs(x):1 if x>0 else -1 for x in c}
        inv=pow(pow(2,len(scope),field),-1,field)
        coeff={}
        for bits in product((0,1),repeat=len(scope)):
            b.tick()
            t=_mask(v for v,k in zip(scope,bits) if k)
            a=inv
            for v,k in zip(scope,bits):
                if k:
                    a=a*signs[v]%field
            coeff[t]=a
        full=_mask(scope)
        for t,a in coeff.items():
            u=t^full
            if t<u:
                b.tick()
                if (a+sigma*coeff[u])%field:
                    raise ValueError("axiom not annihilated by signed pairing")
                pairs+=1
    return pairs


def certify(s,n,f,b,*,field=3,degree=None,odd=True):
    degree=s-1 if degree is None else degree
    _params(s,degree,field)
    c=torus_certificate(s,n,f,b,odd=odd)
    r={"schema":SCHEMA,"side":s,"input_sha256":fingerprint(n,f),
       "field":field,"degree":degree,"torus":c,
       "balanced_cut_lower":2*s,"max_symmetric_difference":2*degree,
       "binary_sum":_binary_sum(f,b),
       "local_coefficient_pairs":_local_pair_checks(f,c["rows"],field,b),
       "binary_refutation_degree_upper":4 if odd else None,
       "odd_field_refutation_degree_lower":degree+1 if odd else None,
       "status":"characteristic_separation" if odd else "sat_control",
       "scope":"Boolean quotient polynomial calculus, degree after square-free reduction"}
    verify(s,n,f,r,b)
    return r


def verify(s,n,clauses,r,b):
    field,degree=r["field"],r["degree"]
    _params(s,degree,field)
    f=validate(n,clauses)
    c=r["torus"]
    verify_torus(s,n,f,c,b)
    odd=c["odd"]
    if (r["schema"]!=SCHEMA or r["side"]!=s or r["input_sha256"]!=fingerprint(n,clauses)
            or r["balanced_cut_lower"]!=2*s or r["max_symmetric_difference"]!=2*degree
            or not 2*degree<2*s or r["binary_refutation_degree_upper"]!=(4 if odd else None)
            or r["odd_field_refutation_degree_lower"]!=(degree+1 if odd else None)
            or r["status"]!=("characteristic_separation" if odd else "sat_control")
            or r["scope"]!="Boolean quotient polynomial calculus, degree after square-free reduction"):
        raise ValueError("invalid characteristic metadata")
    if r["binary_sum"]!=_binary_sum(f,b) or r["binary_sum"]!=([0] if odd else []):
        raise ValueError("incorrect GF(2) clause sum")
    if r["local_coefficient_pairs"]!=_local_pair_checks(f,c["rows"],field,b):
        raise ValueError("incorrect character pairing count")
    # The v22 family verifier establishes exact graph incidence. Check
    # explicitly that every vertex scope is a singleton cut with its
    # declared sign. The general balanced-cut/transitivity argument is
    # documented, not obtained by enumerating the monomial space.
    for i,(vs,rhs) in enumerate(c["rows"]):
        relation=signed_relation(s,c["rows"],0,_mask(vs),degree,b)
        if relation!={"support":[i],"sign":(-1)**rhs}:
            raise ValueError("invalid singleton signed cut")
    if not odd:
        for clause in f:
            b.tick()
            if not any(x<0 for x in clause):
                raise ValueError("zero assignment fails")
    return True
