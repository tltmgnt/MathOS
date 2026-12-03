"""Characteristic-adaptive constructive proofs and conditional size transfer.

All positive certificates use ordinary (unreduced) square-free
polynomials. Odd-field lower bounds use the documented signed-cut
argument and the imported IPS size-degree theorem, not a search.
"""
from collections import defaultdict
from itertools import combinations
from .pnp_expander_size import family,certify as expander_cert,verify as verify_expander
from .pnp_growing_width import family as torus_family
from .pnp_characteristic import certify as torus_cert,verify as verify_torus
from remetheon.research.pnp_structural_kernel import validate,Budget
from remetheon.research.pnp_unified_portfolio import fingerprint

IPS="https://doi.org/10.1007/s000370050024"
SCHEMA="mathos-pnp-field-portfolio/1"


def budget():
    return Budget(seconds=30,max_steps=20_000_000,max_cells=200_000)


def _add(a,c,p,b,scale=1):
    q=a.copy()
    b.tick(1+len(a)+len(c))
    for t,v in c.items():
        k=(q.get(t,0)+scale*v)%p
        if k:
            q[t]=k
        else:
            q.pop(t,None)
    return q


def _clause(c,p,b):
    a={0:1}
    for x in c:
        bit=1<<(abs(x)-1)
        if x>0:
            q=a.copy()
            for t,v in a.items():
                b.tick()
                q[t|bit]=(-v)%p
        else:
            q={t|bit:v for t,v in a.items()}
            b.tick(1+len(a))
        a=q
    return a


class Ledger:
    def __init__(self,p,b):
        self.p=p
        self.b=b
        self.stats={"axioms":0,"additions":0,"multiplications":0,
                    "scalar_steps":0,"monomial_occurrences":0,"degree":0}

    def line(self,q,kind):
        self.stats[kind]+=1
        self.stats["monomial_occurrences"]+=len(q)
        self.stats["degree"]=max(self.stats["degree"],max((t.bit_count() for t in q),default=0))
        self.b.tick()
        return q

    def axiom(self,c):
        return self.line(_clause(c,self.p,self.b),"axioms")

    def add(self,a,c,scale=1):
        return self.line(_add(a,c,self.p,self.b,scale),"additions")

    def sum(self,items):
        if not items:
            raise ValueError("empty proof sum")
        while len(items)>1:
            items=[self.add(items[i],items[i+1]) if i+1<len(items) else items[i]
                   for i in range(0,len(items),2)]
        return items[0]

    def multiply(self,a,v):
        bit=1<<(v-1)
        if any(t&bit for t in a):
            raise ValueError("not an ordinary square-free multiplication")
        return self.line({t|bit:c for t,c in a.items()},"multiplications")

    def finish(self,q):
        if set(q)!={0} or not q[0]:
            raise ValueError("not a constant contradiction")
        if q[0]!=1:
            q=self.line({0:1},"scalar_steps") # scale by inverse of q[0]
        return self.stats.copy()


def binary_proof(n,f,rows,b):
    """Deterministic compact recipe; replay every local and global addition."""
    groups=defaultdict(list)
    for c in validate(n,f):
        groups[tuple(sorted(abs(x) for x in c))].append(c)
    ledger=Ledger(2,b)
    equations=[]
    if len(groups)!=len(rows):
        raise ValueError("scope coverage mismatch")
    for vs,rhs in rows:
        block=groups.pop(tuple(vs),None)
        if not block:
            raise ValueError("missing parity scope")
        q=ledger.sum([ledger.axiom(c) for c in block])
        expected={1<<(v-1):1 for v in vs}
        if rhs:
            expected[0]=1
        if q!=expected:
            raise ValueError("parity polynomial mismatch")
        equations.append(q)
    if groups:
        raise ValueError("extra scope")
    return ledger.finish(ledger.sum(equations))


def cycle(m):
    if type(m) is not int or not 4<=m<=96:
        raise ValueError("invalid cycle size")
    rows=[tuple(sorted((i+1,(i+1)%m+1,(i+2)%m+1))) for i in range(m)]
    f=[]
    for vs in rows:
        f.append(vs)
        f.extend(tuple(-v for v in pair) for pair in combinations(vs,2))
    return m,tuple(f),rows


def ternary_proof(n,f,rows,b):
    ledger=Ledger(3,b)
    expected=[]
    equations=[]
    for vs in rows:
        a,c,d=vs
        block=[tuple(vs),(-a,-c),(-a,-d),(-c,-d)]
        expected.extend(block)
        q,ac,ad,cd=[ledger.axiom(cl) for cl in block]
        triple=ledger.multiply(ac,d)
        for pair in (ac,ad,cd):
            q=ledger.add(q,pair,scale=-1)
        q=ledger.add(q,triple)
        target={0:1,**{1<<(v-1):2 for v in vs}}
        if q!=target:
            raise ValueError("exact-one polynomial mismatch")
        equations.append(q)
    if sorted(validate(n,f))!=sorted(expected):
        raise ValueError("exact-one clause cover mismatch")
    return ledger.finish(ledger.sum(equations))


def _bound(n,vertices,w0,cut,odd,kind):
    # If D < cut/2 the signed-cut kernel excludes 1.
    lower=max(w0,(cut+1)//2) if odd else None
    gap=max(0,lower-w0) if odd else None
    return {"initial_degree":w0,"balanced_cut_lower":cut,
            "odd_field_degree_lower":lower,
            "ips_exponent_parameter":None if gap is None else [gap*gap,n],
            "size_theorem":IPS,
            "asymptotic_odd_field_size":"2^Omega(n)" if odd and kind=="expander" else None,
            "exact_finite_size_lower":None}


def _sat(n,f,bits,b):
    if len(bits)!=n or any(type(x) is not bool for x in bits):
        raise ValueError("invalid model")
    for c in f:
        b.tick(1+len(c))
        if not any(bits[abs(x)-1]==(x>0) for x in c):
            raise ValueError("model violates clause")


def graph_case(kind,s,odd):
    if kind=="expander":
        n,f,rows=family(s,odd=odd)
        cert=expander_cert(s,odd=odd,b=budget())
        cut=(s*s+4)//5
        w0=max(len(vs) for vs,_ in rows)
        model=None if odd else cert["decision_proof"]["assignment"]
    elif kind=="torus":
        n,f,rows=torus_family(s,odd=odd)
        cert=torus_cert(s,n,f,budget(),odd=odd)
        cut=2*s
        w0=4
        model=None if odd else [False]*n
    else:
        raise ValueError("unknown graph family")
    stats=binary_proof(n,f,rows,budget()) if odd else None
    return {"schema":SCHEMA,"kind":kind,"size":s,"odd":odd,
            "input_sha256":fingerprint(n,f),"variables":n,"clauses":len(f),
            "premises":cert,"bound":_bound(n,s*s,w0,cut,odd,kind),
            "selected_field":2 if odd else None,"decision":"unsat" if odd else "sat",
            "proof_stats":stats,"model":model}


def verify_graph(r):
    kind,s,odd=r["kind"],r["size"],r["odd"]
    if type(odd) is not bool or r["schema"]!=SCHEMA:
        raise ValueError("invalid graph case")
    if kind=="expander":
        n,f,rows=family(s,odd=odd)
        verify_expander(s,n,f,r["premises"],budget())
        cut=(s*s+4)//5
    elif kind=="torus":
        n,f,rows=torus_family(s,odd=odd)
        verify_torus(s,n,f,r["premises"],budget())
        cut=2*s
    else:
        raise ValueError("unknown graph family")
    if kind=="expander" and r["premises"]["odd"] is not odd:
        raise ValueError("charge mismatch")
    if kind=="torus" and r["premises"]["torus"]["odd"] is not odd:
        raise ValueError("charge mismatch")
    w0=max(len(vs) for vs,_ in rows)
    if (r["variables"],r["clauses"],r["input_sha256"])!=(n,len(f),fingerprint(n,f)) or r["bound"]!=_bound(n,s*s,w0,cut,odd,kind):
        raise ValueError("incorrect size or bound")
    if odd:
        if r["decision"]!="unsat" or r["selected_field"]!=2 or r["model"] is not None or r["proof_stats"]!=binary_proof(n,f,rows,budget()):
            raise ValueError("incorrect binary proof")
    else:
        if r["decision"]!="sat" or r["selected_field"] is not None or r["proof_stats"] is not None:
            raise ValueError("SAT control mismatch")
        _sat(n,f,r["model"],budget())
    return True


def cycle_case(m):
    n,f,rows=cycle(m)
    unsat=m%3!=0
    return {"schema":SCHEMA,"kind":"cycle_exact_one","size":m,"variables":n,
            "clauses":len(f),"input_sha256":fingerprint(n,f),
            "selected_field":3 if unsat else None,"decision":"unsat" if unsat else "sat",
            "proof_stats":ternary_proof(n,f,rows,budget()) if unsat else None,
            "model":None if unsat else [i%3==0 for i in range(m)]}


def verify_cycle(r):
    m=r["size"]
    n,f,rows=cycle(m)
    if (r["schema"]!=SCHEMA or r["kind"]!="cycle_exact_one" or
            (r["variables"],r["clauses"],r["input_sha256"])!=(n,len(f),fingerprint(n,f))):
        raise ValueError("invalid cycle binding")
    if m%3:
        if r["decision"]!="unsat" or r["selected_field"]!=3 or r["model"] is not None or r["proof_stats"]!=ternary_proof(n,f,rows,budget()):
            raise ValueError("incorrect ternary proof")
    else:
        if r["decision"]!="sat" or r["selected_field"] is not None or r["proof_stats"] is not None:
            raise ValueError("incorrect SAT control")
        _sat(n,f,r["model"],budget())
    return True
