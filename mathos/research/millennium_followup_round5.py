"""Seven-track exact research follow-up; not a Millennium proof.

Independent finite checks of conditional or restricted derivations, plus
the existing unified domain-router replay. No canonical promotion.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from math import comb
import json

from mathos.research import domain_router as router
from mathos.research.millennium_followup_round4 import separator_count


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def replay(op, args, expected):
    req = router.request(op, args)
    cert = router.compute(req)
    receipt = router.verify(req, cert)
    require(receipt is not None and receipt["resolved"], op)
    require(receipt["observation"] == expected, op + " observation")
    return {"operation": op, "observation": expected, "assurance": receipt["assurance"],
            "obligation": receipt["obligation"]}


def rh():
    # Synthetic conjugate/reciprocal Li-style moment model, not zeta zeros.
    rows = []
    for N, M, later in [(4,2,6),(8,64,192),(16,64,192),(32,512,1536)]:
        r = Q(M+1,M)
        a,b = Q(1),Q(0)
        for n in range(1,N+1):
            a,b = (3*a-4*b)/5,(4*a+3*b)/5
            require(4-2*a-r**n-r**(-n)>0,"positive prefix")
        require(r**later>6,"eventual negative")
        rows.append({"prefix":N,"r":str(r),"negative_index":later})
    return {"synthetic_controls":rows,
            "repository_replay":replay("zeta.enclosure",dict(sigma=2,t=0,terms=16,bits=32,method="dirichlet"),"nonzero_enclosed")}


def pnp():
    # Equality CNF x_i iff y_i: all 2^n residual functions are distinct
    # after reading the x variables; interleaving uses one live bit.
    rows=[]
    for n in range(1,9):
        clauses=[c for i in range(1,n+1) for c in [(-i,n+i),(i,-(n+i))]]
        cross=separator_count(2*n,clauses)
        inter=separator_count(2*n,[c for i in range(1,2*n,2) for c in [(-i,i+1),(i,-(i+1))]])
        require(cross["count"]==inter["count"]==2**n,"count")
        require(cross["peak_states"]==2**n and inter["peak_states"]==2,"ordering")
        rows.append({"pairs":n,"crossing_states":cross["peak_states"],"interleaved_states":inter["peak_states"]})
    c={"n":2,"gates":[{"op":"and","args":[1,2]}],"output":3}
    return {"controls":rows,"repository_replay":replay("circuit.anf_compare",{"left":c,"right":c},"equivalent")}


def ns():
    # If a differentiable nonnegative Y obeys Y' <= -a Y+b Y^3
    # and a>bY0^2, comparison gives decay at rate a-bY0^2.
    rows=[]
    for a,b,y in [(2,1,1),(5,2,1),(10,3,1),(4,1,1)]:
        margin=Q(a-b*y*y)
        require(margin>0,"strict barrier")
        rows.append({"a":a,"b":b,"Y0":y,"decay_rate":str(margin)})
    modes=[[1,0,0],[-1,0,0]]
    return {"conditional_barriers":rows,"repository_replay":replay("fluid.instantaneous",
        {"modes":modes,"rows":[{"k":k,"u":[[0,0],[1,0],[0,0]]} for k in modes],
         "viscosity":"1/3","orders":[0,1]},"instantaneous_full_rhs_retained")}


def ym():
    rows=[]
    for r in map(Q,["1/2","2/3","3/4","9/10"]):
        n=1
        while r**n>Q(1,100):
            n+=1
        require(r**(n-1)>Q(1,100),"minimal threshold")
        rows.append({"support_upper":str(r),"one_percent_from":n})
    return {"conditional_moment_bounds":rows,"repository_replay":replay("gauge.finite_gap",
        {"colors":2,"shape":[4],"links":[],"delta":2},"lower_bound")}


def matchings(lo,hi):
    if lo>hi:
        yield ()
        return
    for j in range(lo+1,hi+1,2):
        for left in matchings(lo+1,j-1):
            for right in matchings(j+1,hi):
                yield ((lo,j),)+left+right


def hodge():
    # In Q[h_1,...,h_2m]/(h_i^2), noncrossing matching
    # products of differences are primitive and have distinct leading terms.
    rows=[]
    for m in range(1,7):
        leads=set()
        for pairs in matchings(0,2*m-1):
            p={0:1}
            for a,b in pairs:
                p={t:c*sign for s,c in p.items() for t,sign in ((s|1<<a,1),(s|1<<b,-1))}
            d={}
            for s,c in p.items():
                for i in range(2*m):
                    if s>>i&1:
                        t=s^(1<<i)
                        d[t]=d.get(t,0)+c
            require(not any(d.values()),"primitive")
            lead=sum(1<<a for a,b in pairs)
            require(lead not in leads,"distinct leading terms")
            leads.add(lead)
        require(len(leads)==comb(2*m,m)-comb(2*m,m-1),"dimension")
        rows.append({"factors":2*m,"primitive_basis_size":len(leads)})
    return {"explicit_basis_controls":rows,"repository_replay":replay("hodge.cycles",
        {"dimensions":[1],"codimension":1,"terms":[[[1],2]]},[[[1],["2","1"]]])}


def bsd():
    # E_1 has rank zero by the classical noncongruence of 1;
    # E_5 has a nonintegral rational point of infinite order (Nagell-Lutz).
    x,y=Q(25,4),Q(75,8)
    require(y*y==x**3-25*x and x.denominator!=1,"rational point")
    rows=[]
    for p in [7,11,19,29,41]:
        counts=[1+sum((y*y-x**3+d*d*x)%p==0 for x in range(p) for y in range(p)) for d in (1,5)]
        require(counts[0]==counts[1],"local trace alias")
        for d in (1,5):
            replay("elliptic.local",{"curve":{"a":-d*d,"b":0},"prime":p},p+1-counts[0])
        rows.append({"prime":p,"trace":p+1-counts[0]})
    return {"matching_traces":rows,"repository_replay":replay("elliptic.nontorsion",
        {"curve":{"a":-25,"b":0},"point":["25/4","75/8"],"primes":[7,11,19]},"nontorsion")}


def poincare():
    facets=[list(t) for t in combinations(range(5),4)]
    simplex=[0,1,2,3]
    rows=[]
    for k in range(13):
        if k:
            v=k+4
            facets.remove(simplex)
            facets.extend([list(t)+[v] for t in combinations(simplex,3)])
            simplex=[0,1,2,v]
        receipt=replay("cohomology.simplicial",{"facets":facets},[1,0,0,1])
        rows.append({"subdivisions":k,"facets":len(facets),"receipt":receipt})
    return {"sphere_controls":rows,"repository_replay":replay("topology.sphere",
        {"facets":facets},"sphere_via_known_poincare")}


def run():
    return {"status":"SCOPED_RESEARCH_NOT_CERTIFIED","canonical_claim_promotions":0,
            **{f.__name__:f() for f in (rh,pnp,ns,ym,hodge,bsd,poincare)}}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
