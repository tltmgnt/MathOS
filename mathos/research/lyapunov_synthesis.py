"""Exact global polynomial Lyapunov SOS certificates and bounded synthesis.

A certificate proves V(0)=0, V >= ||x||^2 and -Lie_F V >= 0 by
rational weighted-square identities. No numerical SDP or general SOS
feasibility claim; the search uses a finite diagonal-monomial template.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import continuous_invariants as c
from mathos.research.operator_algebra import _encode, _decode
from mathos.research.polynomial_conservation import _add, _mul
from mathos.research.rational_operator_trace import _RationalGraph
from mathos.research.composed_operator_trace import bundle_graph


def _units(n):
    return [tuple(int(i==j) for i in range(n)) for j in range(n)]


def _norm(n):
    return {tuple(2*a for a in m):Fraction(1) for m in _units(n)}


def _field(field):
    n,f=c._read(field)
    if any((0,)*n in p for p in f):
        raise ValueError("origin must be an equilibrium")
    return n,f


def _squares(raw,n):
    if type(raw) is not list:
        raise ValueError("SOS list required")
    out=[]
    for term in raw:
        charge_work(1)
        if type(term) is not dict or set(term)!={"weight","polynomial"}:
            raise ValueError("invalid weighted square")
        w=Fraction(term["weight"])
        if type(term["weight"]) is not str or w<=0 or str(w)!=term["weight"]:
            raise ValueError("canonical positive rational weight required")
        charge_work(len(term["polynomial"])+1)
        p=_decode(term["polynomial"],n)
        if not p:
            raise ValueError("zero square not canonical")
        out.append((w,p))
    return out


def _pack(squares):
    return [{"weight":str(w),"polynomial":_encode(p)} for w,p in squares]


def _value(squares):
    out={}
    for w,p in squares:
        _add(out,_mul(p,p),w)
    return out


def _check(field,item):
    n,f=_field(field)
    fields={"version","field","polynomial","positivity","decay"}
    if (type(item) is not dict or set(item)!=fields
            or item["version"]!="global-lyapunov-sos/v1" or item["field"]!=_digest(field)):
        raise ValueError("certificate binding mismatch")
    charge_work(len(item["polynomial"])+1)
    v=_decode(item["polynomial"],n)
    if not v or (0,)*n in v:
        raise ValueError("V must vanish at origin and be nonzero")
    pos=_squares(item["positivity"],n)
    decay=_squares(item["decay"],n)
    lower=_norm(n)
    _add(lower,_value(pos))
    if lower!=v:
        raise ValueError("positivity identity mismatch")
    d=_decode(c.lie_derivative(field,item["polynomial"]),n)
    target={}
    _add(target,d,-1)
    if target!=_value(decay):
        raise ValueError("decay identity mismatch")
    return v,f,pos,decay


def certificate(field,polynomial,positivity,decay):
    item={"version":"global-lyapunov-sos/v1","field":_digest(field),
          "polynomial":polynomial,"positivity":positivity,"decay":decay}
    _check(field,item)
    return json.loads(_json(item))


def verify(field,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            _check(field,item)
            result={"status":"lyapunov_checked","assurance":"exact_sos_replay_not_kernel",
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def _graph_squares(g,squares):
    return g.sum([g.mul(g.rational(w),g.mul(g.polynomial(p),g.polynomial(p)))
                  for w,p in squares])


def obligations(field,item):
    v,f,pos,decay=_check(field,item)
    n=field["dimension"]
    g=_RationalGraph(n)
    first=g.equality(g.polynomial(v),g.sum([g.polynomial(_norm(n)),_graph_squares(g,pos)]))
    g=_RationalGraph(n)
    terms=[g.mul(g.polynomial(c._partial(v,i)),g.polynomial(fi)) for i,fi in enumerate(f)]
    second=g.equality(g.mul(g.integer(-1),g.sum(terms)),_graph_squares(g,decay))
    return [first,second]


def prove(memory,field,item,*,work_cap,check_cap):
    """Kernel replay of the two rational identities, not analytic inequalities."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            graphs=obligations(field,item)
            ids=[memory.admit(g,{"kind":"strategy","strategy":"rational_ring"},
                              profile=MATHLIB_PROFILE) for g in graphs]
            graph=bundle_graph(graphs)
            recipe={"kind":"kernel_compose","rule":"ordered_conjunction","arguments":ids}
            rid=memory.admit(graph,recipe,profile=MATHLIB_PROFILE)
            checked=memory.replay(rid)
            claim=_contract(MATHLIB_PROFILE,graph)
            if (checked["record"]["graph"]!=graph or checked["record"]["profile"]!=MATHLIB_PROFILE
                    or checked["record"]["recipe"]!=recipe or checked["evidence"].get("status")!="kernel_checked"
                    or any(checked["evidence"].get(k)!=v for k,v in claim.items())):
                raise ValueError("SOS identity replay mismatch")
            result={"status":"kernel_checked_identities","proof":rid,"component_proofs":ids,
                    "goal":claim["id"],"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def _fixed_gram(p,n):
    """One deterministic Gram assignment and exact PSD square extraction.

    Use half-exponents of positive even terms as the monomial basis.
    Allocate even diagonal terms there; assign remaining terms to the
    first matching distinct pair. Failure is inconclusive.
    """
    keys=sorted(tuple(a//2 for a in m) for m,v in p.items()
                if v>0 and all(a%2==0 for a in m))
    size=len(keys)
    charge_work(size*size+1)
    A=[[Fraction(0) for _ in keys] for _ in keys]
    for m,v in sorted(p.items()):
        charge_work(n+1)
        half=tuple(a//2 for a in m)
        if all(a%2==0 for a in m) and half in keys:
            i=keys.index(half)
            A[i][i]=v
            continue
        found=False
        for i in range(size):
            for j in range(i+1,size):
                charge_work(n+1)
                if tuple(a+b for a,b in zip(keys[i],keys[j]))==m:
                    A[i][j]=A[j][i]=v/2
                    found=True
                    break
            if found:
                break
        if not found:
            return None
    squares=[]
    for i in range(size):
        charge_work(size+1)
        pivot=A[i][i]
        if pivot<0 or (not pivot and any(A[i][j] for j in range(i+1,size))):
            return None
        if not pivot:
            continue
        q={keys[j]:A[i][j]/pivot for j in range(i,size) if A[i][j]}
        squares.append((pivot,q))
        for j in range(i+1,size):
            for k in range(i+1,size):
                charge_work(1)
                A[j][k]-=A[i][j]*A[i][k]/pivot
    if _value(squares)!=p:
        raise ArithmeticError("Gram decomposition identity mismatch")
    return squares


def problem(field,monomials=None,*,max_weight=4):
    n,_=_field(field)
    if type(max_weight) is not int or max_weight<1:
        raise ValueError("positive integer weight ceiling required")
    if monomials is None:
        monomials=[list(m) for m in sorted(_units(n))]
    if type(monomials) is not list:
        raise ValueError("monomial roster required")
    keys=[]
    for m in monomials:
        charge_work(n+1)
        if (type(m) is not list or len(m)!=n
                or any(type(a) is not int or a<0 for a in m) or not any(m)):
            raise ValueError("nonconstant monomial required")
        keys.append(tuple(m))
    if len(set(keys))!=len(keys) or not set(_units(n))<=set(keys):
        raise ValueError("distinct monomials including all coordinates required")
    return json.loads(_json({"version":"lyapunov-template/v1","field":field,
                            "monomials":[list(m) for m in sorted(keys)],"max_weight":max_weight}))


def _template(p):
    if type(p) is not dict or set(p)!={"version","field","monomials","max_weight"}:
        raise ValueError("invalid synthesis problem")
    if _json(problem(p["field"],p["monomials"],max_weight=p["max_weight"]))!=_json(p):
        raise ValueError("template binding mismatch")
    return _field(p["field"])[0]


class LyapunovResearch:
    """Persistent finite template search, one weight tuple per atomic step."""
    def __init__(self,memory,p):
        self.db=memory.db
        self.problem=json.loads(_json(p))
        self.n=_template(self.problem)
        self.project=_digest(self.problem)
        self.keys=[tuple(m) for m in self.problem["monomials"]]
        self.base=self.problem["max_weight"]
        self.count=self.base**len(self.keys)
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        self.db.execute("""CREATE TABLE IF NOT EXISTS lyapunov_project
            (id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        s={"index":0,"certificate":None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO lyapunov_project VALUES (?,?,?)",
                            (self.project,_json(s),_digest(s)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT state,checksum FROM lyapunov_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing Lyapunov checkpoint")
        s=json.loads(row[0])
        if (_digest(s)!=row[1] or set(s)!={"index","certificate"}
                or type(s["index"]) is not int or not 0<=s["index"]<=self.count):
            raise ValueError("invalid Lyapunov checkpoint")
        return s,row[1]

    def snapshot(self):
        s,_=self._load()
        return {"project":self.project,"tested":s["index"],"total":self.count,
                "found":s["certificate"] is not None}

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
            try:
                charge_work(1)
                s,previous=self._load()
                item=s["certificate"]
                if item is not None:
                    _check(self.problem["field"],item)
                elif s["index"]<self.count:
                    idx=s["index"]
                    v={}
                    pos=[]
                    units=set(_units(self.n))
                    for m in self.keys:
                        charge_work(self.n+1)
                        idx,digit=divmod(idx,self.base)
                        w=Fraction(digit+1)
                        v[tuple(2*a for a in m)]=w
                        remainder=w-int(m in units)
                        if remainder:
                            pos.append((remainder,{m:Fraction(1)}))
                    field=self.problem["field"]
                    dv=_decode(c.lie_derivative(field,_encode(v)),self.n)
                    decay=_fixed_gram({m:-a for m,a in dv.items()},self.n)
                    if decay is not None:
                        item=certificate(field,_encode(v),_pack(pos),_pack(decay))
                        s["certificate"]=item
                    s["index"]+=1
                    with self.db:
                        cur=self.db.execute("UPDATE lyapunov_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(s),_digest(s),self.project,previous))
                        if cur.rowcount!=1:
                            raise ValueError("Lyapunov checkpoint changed")
                status="found" if item is not None else ("exhausted" if s["index"]==self.count else "progress")
                result={"status":status,"tested":s["index"],"certificate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {**result,"usage":usage}
