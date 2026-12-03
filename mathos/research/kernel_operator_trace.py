"""Kernel obligations for concrete portable reduction traces.

Each edge receives two independent goals: conservation of the evaluated
sparse state and strict descent of its encoded leading rank. A final
length inequality and exact quotient identity complete the obligation
set. Python checks representation, leading-term selection and the
symbolic ideal certificate; these are not yet refined in Lean.
"""
import json
from math import lcm

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _decode, _key
from mathos.research.operator_ideal import _basis
from mathos.research.operator_refinement import quotient_graph
from mathos.research.operator_trace import verify_trace


class _Graph:
    def __init__(self):
        self.nodes = []
    def emit(self, op, **kw):
        charge_work(1 + len(kw.get("args", ())))
        self.nodes.append({"op": op, **kw})
        return len(self.nodes)-1
    def const(self, name):
        return self.emit("const", name=name)
    def num(self, n):
        return self.emit("nat", value=n)
    def binary(self, name, a, b):
        return self.emit("app", fn=self.const(name), args=[a,b])
    def add(self, a, b):
        return self.binary("HAdd.hAdd",a,b)
    def mul(self, a, b):
        return self.binary("HMul.hMul",a,b)
    def total(self, terms):
        if not terms:
            return self.num(0)
        while len(terms)>1:
            terms=[self.add(terms[i],terms[i+1]) if i+1<len(terms) else terms[i]
                   for i in range(0,len(terms),2)]
        return terms[0]
    def finish(self, root):
        graph={"nodes":self.nodes,"root":root}
        _contract(MATHLIB_PROFILE,graph)
        return graph


def _components(state, basis, dimension):
    """Unnormalized sum of pending, remainder and quotient products."""
    for key in ("pending","remainder"):
        for m,c in sorted(_decode(state[key],dimension).items()):
            charge_work(1)
            yield c,(m,)
    for raw,g in zip(state["quotients"],basis):
        for m,c in sorted(_decode(raw,dimension).items()):
            for n,b in sorted(g.items()):
                charge_work(1)
                yield c*b,(m,n)


def _conservation_graph(before,after,basis,dimension):
    terms=list(_components(before,basis,dimension))
    terms.extend((-c,ms) for c,ms in _components(after,basis,dimension))
    scale=1
    for c,_ in terms:
        charge_work(1)
        scale=lcm(scale,c.denominator)
    g=_Graph()
    typ=g.const("Nat")
    variables=[g.emit("var",binder=i) for i in range(dimension)]
    def mono(m):
        term=g.num(1)
        for x,k in zip(variables,m):
            while k:
                charge_work(1)
                if k%2:
                    term=g.mul(term,x)
                k//=2
                if k:
                    x=g.mul(x,x)
        return term
    positive,negative=[],[]
    for c,ms in terms:
        value=c*scale
        if value.denominator!=1 or not value:
            raise ValueError("invalid scaled state coefficient")
        term=g.num(abs(value.numerator))
        for m in ms:
            term=g.mul(term,mono(m))
        (positive if value>0 else negative).append(term)
    root=g.emit("eq",left=g.total(positive),right=g.total(negative))
    for i in reversed(range(dimension)):
        root=g.emit("forall",binder=i,domain=typ,body=root)
    return g.finish(root)


def _rank_expr(g,state,dimension,degree):
    pending=_decode(state["pending"],dimension)
    if not pending:
        return g.num(0)
    lead=max(pending,key=_key)
    # Preserve the Horner expression rather than asserting precomputed ranks.
    rank=g.total([g.num(e) for e in lead])
    for e in lead:
        rank=g.add(g.mul(rank,g.num(degree+1)),g.num(e))
    return g.add(rank,g.num(1))


def _rank_graph(before,after,dimension,degree):
    g=_Graph()
    a=_rank_expr(g,before,dimension,degree)
    b=_rank_expr(g,after,dimension,degree)
    return g.finish(g.binary("Nat.lt",b,a))


def _length_graph(trace,dimension,degree):
    g=_Graph()
    rank=_rank_expr(g,trace["states"][0],dimension,degree)
    return g.finish(g.binary("Nat.le",g.num(len(trace["states"])-1),rank))


def obligation_count(trace):
    return 2*(len(trace["states"])-1)+2


def _obligation(problem,certificate,operator,trace,index):
    dimension=problem["variables"]
    source=_decode(operator,dimension)
    degree=max((sum(m) for m in source),default=0)
    edges=len(trace["states"])-1
    if type(index) is not int or not 0<=index<2*edges+2:
        raise ValueError("invalid trace obligation index")
    if index<2*edges:
        step=index//2
        before,after=trace["states"][step:step+2]
        if index%2:
            return {"kind":"rank_descent","step":step,
                    "graph":_rank_graph(before,after,dimension,degree),
                    "strategy":"normalize_numbers"}
        return {"kind":"conservation","step":step,
                "graph":_conservation_graph(before,after,_basis(problem,certificate),dimension),
                "strategy":"ring"}
    if index==2*edges:
        return {"kind":"length_bound","graph":_length_graph(trace,dimension,degree),
                "strategy":"normalize_numbers"}
    return {"kind":"quotient_equation",
            "graph":quotient_graph(problem,certificate,trace["witness"]),
            "strategy":"ring"}


def trace_obligation(problem,certificate,operator,trace,index):
    """Translate an exact bound and symbolically validated trace obligation."""
    if not verify_trace(problem,certificate,operator,trace):
        raise ValueError("invalid portable trace")
    return _obligation(problem,certificate,operator,trace,index)


class KernelTraceResearch:
    """Durable admission/replay cursor for separate trace obligations.

    Historical completions are not current evidence. replay_all checks the
    exact entire obligation set again, including quarantined records.
    """
    _schema="kernel-trace/v1"

    def __init__(self,memory,problem,certificate,operator,trace):
        self.memory,self.db=memory,memory.db
        self.problem,self.certificate,self.operator,self.trace=json.loads(
            json.dumps([problem,certificate,operator,trace]))
        self.project=_digest({"schema":self._schema,"problem":self.problem,
                              "ideal":self.certificate,"operator":self.operator,"trace":self.trace})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS kernel_operator_trace(
          project TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        state={"rounds":0,"completed":[],"pending":None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO kernel_operator_trace VALUES(?,?,?)",
                            (self.project,json.dumps(state),_digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("trace checking requires idle single-writer memory")

    def _load(self):
        self._idle()
        row=self.db.execute("SELECT state,checksum FROM kernel_operator_trace WHERE project=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing trace checkpoint")
        state=json.loads(row[0])
        if (_digest(state)!=row[1] or set(state)!={"rounds","completed","pending"}
                or type(state["rounds"]) is not int or state["rounds"]<0
                or type(state["completed"]) is not list
                or any(type(r) is not str for r in state["completed"])
                or (state["pending"] is not None and type(state["pending"]) is not str)):
            raise ValueError("invalid trace checkpoint")
        return state,row[1]

    def _save(self,state,previous):
        self._idle()
        checksum=_digest(state)
        with self.db:
            changed=self.db.execute("UPDATE kernel_operator_trace SET state=?,checksum=? "
                                    "WHERE project=? AND checksum=?",
                                    (json.dumps(state),checksum,self.project,previous)).rowcount
            if changed!=1:
                raise ValueError("trace checkpoint changed")
        return checksum

    def _validate(self):
        if not verify_trace(self.problem,self.certificate,self.operator,self.trace):
            raise ValueError("invalid portable trace")
        return obligation_count(self.trace)

    def _goal(self,index):
        return _obligation(self.problem,self.certificate,self.operator,self.trace,index)

    def _replay(self,rid,job):
        graph=job["graph"]
        claim=_contract(MATHLIB_PROFILE,graph)
        item=self.memory.replay(rid)
        if (item["record"]["graph"]!=graph or item["record"]["profile"]!=MATHLIB_PROFILE
                or item["evidence"].get("status")!="kernel_checked"
                or any(item["evidence"].get(k)!=v for k,v in claim.items())):
            raise ValueError("trace obligation replay mismatch")
        return {"goal":claim["id"],"proof":rid,"kind":job["kind"]}

    def snapshot(self):
        state,_=self._load()
        return {"project":self.project,"rounds":state["rounds"],
                "completed_history":len(state["completed"]),
                "records":state["completed"],"pending_proof":state["pending"]}

    def advance(self,*,work_cap,check_cap):
        state,previous=self._load()
        state["rounds"]+=1
        result={"status":"deferred","reason":"resource_limit"}
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                count=self._validate()
                index=len(state["completed"])
                if index>count or (index==count and state["pending"] is not None):
                    raise ValueError("trace cursor outside obligation set")
                if index==count:
                    result={"status":"historical_completion","obligations":count}
                elif check_cap==0:
                    result={"status":"deferred","reason":"no_checker_allowance"}
                else:
                    job=self._goal(index)
                    if state["pending"] is None:
                        state["pending"]=self.memory.admit(job["graph"],
                            {"kind":"strategy","strategy":job["strategy"]},profile=MATHLIB_PROFILE)
                        previous=self._save(state,previous)
                    evidence=self._replay(state["pending"],job)
                    state["completed"].append(state["pending"])
                    state["pending"]=None
                    result={"status":"obligation_checked","index":index,**evidence}
            except ResourceLimitError:
                pass
            except ReplayFailure as exc:
                result={"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
                if "diagnostic" in exc.report:
                    result["diagnostic"]=exc.report["diagnostic"]
            except ValueError:
                result={"status":"deferred","reason":"invalid_input_or_replay"}
            self._save(state,previous)
            usage=allowance.snapshot()
        return {**self.snapshot(),"result":result,"usage":usage}

    def replay_all(self,*,work_cap,check_cap):
        """Fresh exact replay of every obligation; no claim on partial replay."""
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                count=self._validate()
                state,_=self._load()
                if len(state["completed"])!=count or state["pending"] is not None:
                    raise ValueError("trace obligations incomplete")
                evidence=[self._replay(rid,self._goal(i))
                          for i,rid in enumerate(state["completed"])]
                result={"status":"kernel_checked_trace_obligations",
                        "trace":_digest(self.trace),"obligations":evidence}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except (ReplayFailure,ValueError):
                result={"status":"deferred","reason":"incomplete_or_invalid_replay"}
            usage=allowance.snapshot()
        return {**result,"usage":usage}
