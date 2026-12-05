"""Exact discovery of polynomial semiconjugacies into homogeneous linear maps.

For fixed rational polynomial F and homogeneous linear G, the equation
H(F)=G(H) is linear in coefficients of the unknown polynomial vector H.
Process its columns one at a time. Constant-only solutions are omitted.
No configured degree ceiling; each step needs a sufficient work grant.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import polynomial_conservation as c
from mathos.research import invariant_transport as t
from mathos.research.operator_algebra import _encode, _decode, _primitive
from mathos.research.rational_operator_trace import _RationalGraph
from mathos.research.composed_operator_trace import bundle_graph


def _inputs(target,source):
    n,f=c._read(target)
    m,g=c._read(source)
    if any(sum(a)!=1 for p in g for a in p):
        raise ValueError("source must be homogeneous linear")
    matrix=[[p.get(tuple(int(i==j) for i in range(m)),Fraction(0))
             for j in range(m)] for p in g]
    return n,m,f,g,matrix


def _check(target,source,item):
    n,m,f,g,_=_inputs(target,source)
    if (type(item) is not dict or set(item)!={"version","target","source","bridge"}
            or item["version"]!="linear-bridge-certificate/v1"
            or item["target"]!=_digest(target) or item["source"]!=_digest(source)):
        raise ValueError("bridge certificate binding mismatch")
    h=item["bridge"]
    if _json(t.bridge(n,m,h["components"]))!=_json(h):
        raise ValueError("bridge dimension mismatch")
    maps=[_decode(p,n) for p in h["components"]]
    if not any(any(a) for p in maps for a in p):
        raise ValueError("constant-only bridge")
    for hi,gi in zip(maps,g):
        if t._compose(hi,f,n)!=t._compose(gi,maps,n):
            raise ValueError("bridge does not intertwine")
    return f,g,maps


def verify(target,source,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            _check(target,source,item)
            result={"status":"bridge_checked","assurance":"exact_polynomial_replay_not_kernel",
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def _column(key,f,matrix,n):
    j,*alpha=key
    alpha=tuple(alpha)
    image={(j,*a):v for a,v in c._monomial_image(alpha,f,n).items()}
    for i,row in enumerate(matrix):
        charge_work(n+1)
        if row[j]:
            c._add(image,{(i,*alpha):row[j]},-1)
    return image


def _decode_row(raw,n,m):
    p=_decode(raw,n+1)
    if any(k[0]>=m for k in p):
        raise ValueError("invalid component index")
    return p


def _reduce(key,f,matrix,rows,n,m):
    image=_column(key,f,matrix,n)
    combination={key:Fraction(1)}
    for row in rows:
        charge_work(1)
        pivot=tuple(row["pivot"])
        factor=image.get(pivot,0)
        if factor:
            c._add(image,_decode_row(row["image"],n,m),-factor)
            c._add(combination,_decode_row(row["combination"],n,m),-factor)
    if image:
        pivot=max(image)
        scale=image[pivot]
        return {"pivot":list(pivot),"image":_encode({a:v/scale for a,v in image.items()}),
                "combination":_encode({a:v/scale for a,v in combination.items()})},None
    maps=[{} for _ in range(m)]
    for (j,*alpha),v in _primitive(combination).items():
        maps[j][tuple(alpha)]=Fraction(v)
    if not any(any(a) for p in maps for a in p):
        return None,None
    return None,t.bridge(n,m,[_encode(p) for p in maps])


def obligations(target,source,item):
    f,g,h=_check(target,source,item)
    graphs=[]
    for hi,gi in zip(h,g):
        arena=_RationalGraph(target["dimension"])
        fx=[arena.polynomial(p) for p in f]
        hx=[arena.polynomial(p) for p in h]
        graphs.append(arena.equality(t._expression(arena,hi,fx),t._expression(arena,gi,hx)))
    return graphs


def prove(memory,target,source,item,*,work_cap,check_cap):
    """Exact independent ring goals and dependency-bound conjunction."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            graphs=obligations(target,source,item)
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
                raise ValueError("bridge proof replay mismatch")
            result={"status":"kernel_checked_bridge","proof":rid,"goal":claim["id"],
                    "component_proofs":ids,"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


class BridgeResearch:
    """Durable graded-lex column elimination; trusted single writer."""
    def __init__(self,memory,target,source):
        self.memory,self.db=memory,memory.db
        self.target,self.source=json.loads(_json(target)),json.loads(_json(source))
        self.n,self.m,self.f,_,self.matrix=_inputs(self.target,self.source)
        self.project=_digest({"version":"linear-bridge-research/v1","target":target,"source":source})
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS linear_bridge_project (
            id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS linear_bridge_candidate (
            project TEXT NOT NULL,seq INTEGER NOT NULL,body TEXT NOT NULL,
            PRIMARY KEY(project,seq));
        """)
        state={"next":[0]*(self.n+1),"rows":[],"steps":0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO linear_bridge_project VALUES (?,?,?)",
                            (self.project,_json(state),_digest(state)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT state,checksum FROM linear_bridge_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing bridge checkpoint")
        state=json.loads(row[0])
        if (_digest(state)!=row[1] or set(state)!={"next","rows","steps"}
                or type(state["steps"]) is not int or state["steps"]<0
                or type(state["next"]) is not list or len(state["next"])!=self.n+1
                or any(type(x) is not int or x<0 for x in state["next"])
                or state["next"][0]>=self.m or type(state["rows"]) is not list):
            raise ValueError("invalid bridge checkpoint")
        return state,row[1]

    def snapshot(self):
        state,_=self._load()
        count=self.db.execute("SELECT COUNT(*) FROM linear_bridge_candidate WHERE project=?",
                              (self.project,)).fetchone()[0]
        return {"project":self.project,"next":state["next"],"steps":state["steps"],
                "rank":len(state["rows"]),"candidate_count":count}

    def candidates(self):
        for raw, in self.db.execute("SELECT body FROM linear_bridge_candidate WHERE project=? ORDER BY seq",
                                    (self.project,)):
            yield json.loads(raw)

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
            try:
                state,previous=self._load()
                key=tuple(state["next"])
                charge_work(self.n+self.m+1)
                row,h=_reduce(key,self.f,self.matrix,state["rows"],self.n,self.m)
                item=None
                if row is not None:
                    state["rows"].append(row)
                    state["rows"].sort(key=lambda r:tuple(r["pivot"]),reverse=True)
                elif h is not None:
                    item={"version":"linear-bridge-certificate/v1","target":_digest(self.target),
                          "source":_digest(self.source),"bridge":h}
                    _check(self.target,self.source,item)
                j,*alpha=key
                state["next"]=[j+1,*alpha] if j+1<self.m else [0,*c._next(tuple(alpha))]
                state["steps"]+=1
                with self.db:
                    cur=self.db.execute("UPDATE linear_bridge_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                        (_json(state),_digest(state),self.project,previous))
                    if cur.rowcount!=1:
                        raise ValueError("bridge checkpoint changed")
                    if item is not None:
                        self.db.execute("INSERT INTO linear_bridge_candidate VALUES (?,?,?)",
                                        (self.project,state["steps"],_json(item)))
                result={"status":"candidate" if item is not None else "progress","column":list(key),
                        "candidate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {**result,"usage":usage}
