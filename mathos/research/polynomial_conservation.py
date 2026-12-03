"""Incremental exact polynomial first integrals of discrete rational maps.

Discover P with P(F(x))=P(x). The search processes one nonconstant
monomial at a time in graded lex order. Independent replay checks
the exact composition, not the elimination history. No fixed degree
ceiling; a finite grant can be renewed. Not a general dynamics solver.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _encode, _decode, _primitive
from mathos.research.rational_operator_trace import _RationalGraph


def polynomial_map(dimension, components):
    if type(dimension) is not int or dimension<1 or type(components) is not list or len(components)!=dimension:
        raise ValueError("invalid polynomial map dimension")
    for raw in components:
        charge_work(len(raw)+1)
        _decode(raw,dimension)
    return json.loads(_json({"version":"rational-polynomial-map/v1",
                             "dimension":dimension,"components":components}))


def _read(problem):
    if type(problem) is not dict or set(problem)!={"version","dimension","components"}:
        raise ValueError("invalid polynomial map")
    n=problem["dimension"]
    if polynomial_map(n,problem["components"])!=problem:
        raise ValueError("invalid map version")
    return n,[_decode(raw,n) for raw in problem["components"]]


def _add(out,p,scale=1):
    for m,c in p.items():
        charge_work(1+len(m))
        v=out.get(m,Fraction(0))+scale*c
        if v:
            out[m]=v
        else:
            out.pop(m,None)


def _mul(a,b):
    out={}
    for m,c in a.items():
        for k,v in b.items():
            charge_work(1+len(m))
            p=tuple(x+y for x,y in zip(m,k))
            q=out.get(p,Fraction(0))+c*v
            if q:
                out[p]=q
            else:
                out.pop(p,None)
    return out


def _monomial_image(m,components,n):
    result={(0,)*n:Fraction(1)}
    for power,p in zip(m,components):
        while power:
            charge_work(1)
            if power&1:
                result=_mul(result,p)
            power//=2
            if power:
                p=_mul(p,p)
    return result


def _difference(m,components,n):
    out=_monomial_image(m,components,n)
    _add(out,{m:Fraction(1)},-1)
    return out


def candidate(problem,p):
    n,_=_read(problem)
    q=_decode(p,n)
    if not q or (0,)*n in q:
        raise ValueError("nonconstant polynomial without constant term required")
    return {"version":"polynomial-first-integral/v1","problem":_digest(problem),
            "polynomial":p}


def _check(problem,item):
    n,components=_read(problem)
    if type(item) is not dict or set(item)!={"version","problem","polynomial"}:
        raise ValueError("invalid integral certificate")
    if _json(candidate(problem,item["polynomial"]))!=_json(item):
        raise ValueError("certificate binding mismatch")
    p=_decode(item["polynomial"],n)
    total={}
    for m,c in p.items():
        _add(total,_monomial_image(m,components,n),c)
    if total!=p:
        raise ValueError("polynomial not conserved")
    return p,components


def verify(problem,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            _check(problem,item)
            result={"status":"invariant_checked","assurance":"exact_polynomial_replay_not_kernel",
                    "problem":_digest(problem),"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,KeyError,TypeError,ArithmeticError,IndexError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _next(m):
    # Lexicographic successor among weak compositions of the same degree,
    # then the first composition of the next total degree.
    tail=m[-1]
    for i in range(len(m)-2,-1,-1):
        charge_work(1)
        if tail:
            return (*m[:i],m[i]+1,*([0]*(len(m)-i-2)),tail-1)
        tail+=m[i]
    return (*([0]*(len(m)-1)),sum(m)+1)


def _reduce(m,components,rows,n):
    image=_difference(m,components,n)
    combo={m:Fraction(1)}
    for row in rows:
        charge_work(1)
        pivot=tuple(row["pivot"])
        factor=image.get(pivot,0)
        if factor:
            _add(image,_decode(row["image"],n),-factor)
            _add(combo,_decode(row["combo"],n),-factor)
    if not image:
        return None,_encode({m:Fraction(v) for m,v in _primitive(combo).items()})
    pivot=max(image)
    scale=image[pivot]
    return {"pivot":list(pivot),
            "image":_encode({m:c/scale for m,c in image.items()}),
            "combo":_encode({m:c/scale for m,c in combo.items()})},None


def _graph(problem,item):
    p,components=_check(problem,item)
    n=problem["dimension"]
    g=_RationalGraph(n)
    substituted=[g.polynomial(f) for f in components]
    terms=[]
    for m,c in sorted(p.items()):
        term=g.rational(c)
        for v,power in zip(substituted,m):
            while power:
                charge_work(1)
                if power&1:
                    term=g.mul(term,v)
                power//=2
                if power:
                    v=g.mul(v,v)
        terms.append(term)
    return g.equality(g.sum(terms),g.polynomial(p))


def prove(memory,problem,item,*,work_cap,check_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
        try:
            graph=_graph(problem,item)
            claim=_contract(MATHLIB_PROFILE,graph)
            rid=memory.admit(graph,{"kind":"strategy","strategy":"rational_ring"},
                             profile=MATHLIB_PROFILE)
            checked=memory.replay(rid)
            if (checked["record"]["graph"]!=graph or checked["record"]["profile"]!=MATHLIB_PROFILE
                    or checked["evidence"].get("status")!="kernel_checked"
                    or any(checked["evidence"].get(k)!=v for k,v in claim.items())):
                raise ValueError("invariant goal replay mismatch")
            result={"status":"kernel_checked","proof":rid,"goal":claim["id"],
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,ArithmeticError,IndexError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


class ConservationResearch:
    """Trusted single-writer incremental search, one durable monomial per step."""
    def __init__(self,memory,problem):
        self.memory,self.db=memory,memory.db
        self.problem=json.loads(_json(problem))
        self.n,self.components=_read(self.problem)
        self.project=_digest({"version":"conservation-research/v1","problem":self.problem})
        if self.db.in_transaction:
            raise ValueError("idle memory required")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS conservation_project (
            id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS conservation_candidate (
            project TEXT NOT NULL,seq INTEGER NOT NULL,body TEXT NOT NULL,
            PRIMARY KEY(project,seq));
        """)
        state={"next":[0]*(self.n-1)+[1],"rows":[],"steps":0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO conservation_project VALUES (?,?,?)",
                            (self.project,_json(state),_digest(state)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle memory required")
        row=self.db.execute("SELECT state,checksum FROM conservation_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing conservation checkpoint")
        state=json.loads(row[0])
        if (_digest(state)!=row[1] or set(state)!={"next","rows","steps"}
                or type(state["steps"]) is not int or state["steps"]<0
                or type(state["next"]) is not list or len(state["next"])!=self.n
                or any(type(x) is not int or x<0 for x in state["next"])
                or not any(state["next"]) or type(state["rows"]) is not list):
            raise ValueError("invalid conservation checkpoint")
        return state,row[1]

    def snapshot(self):
        state,_=self._load()
        count=self.db.execute("SELECT COUNT(*) FROM conservation_candidate WHERE project=?",
                              (self.project,)).fetchone()[0]
        return {"project":self.project,"next":state["next"],"steps":state["steps"],
                "rank":len(state["rows"]),"candidate_count":count}

    def candidates(self):
        """Historical candidate data; verify or prove before use."""
        for raw, in self.db.execute("SELECT body FROM conservation_candidate WHERE project=? ORDER BY seq",
                                    (self.project,)):
            yield json.loads(raw)

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
            try:
                state,previous=self._load()
                m=tuple(state["next"])
                charge_work(self.n+1)
                row,relation=_reduce(m,self.components,state["rows"],self.n)
                item=None
                if row is not None:
                    state["rows"].append(row)
                    state["rows"].sort(key=lambda r:tuple(r["pivot"]),reverse=True)
                else:
                    item=candidate(self.problem,relation)
                    _check(self.problem,item)
                state["next"]=list(_next(m))
                state["steps"]+=1
                with self.db:
                    changed=self.db.execute("UPDATE conservation_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(state),_digest(state),self.project,previous)).rowcount
                    if changed!=1:
                        raise ValueError("checkpoint changed")
                    if item is not None:
                        self.db.execute("INSERT INTO conservation_candidate VALUES (?,?,?)",
                                        (self.project,state["steps"],_json(item)))
                result={"status":"candidate" if item is not None else "progress",
                        "monomial":list(m),"candidate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=allowance.snapshot()
        return {**result,"usage":usage}
