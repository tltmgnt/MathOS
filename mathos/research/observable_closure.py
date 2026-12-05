"""Incremental finite-dimensional invariant observable spaces.

Start with caller-selected polynomials, close their rational span under
pullback by F. When closure is reached, the basis gives H and a derived
linear map G with H(F)=G(H). No finite-dimensional closure guarantee.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import polynomial_conservation as c
from mathos.research import invariant_transport as t
from mathos.research import polynomial_bridge_discovery as b
from mathos.research.operator_algebra import _encode, _decode


def problem(system,seeds):
    n,_=c._read(system)
    if type(seeds) is not list or not seeds:
        raise ValueError("nonempty observable roster required")
    for p in seeds:
        charge_work(len(p)+1)
        if not _decode(p,n):
            raise ValueError("zero seed")
    return json.loads(_json({"version":"observable-closure/v1","system":system,"seeds":seeds}))


def _read(p):
    if type(p) is not dict or set(p)!={"version","system","seeds"}:
        raise ValueError("invalid observable closure problem")
    if _json(problem(p["system"],p["seeds"]))!=_json(p):
        raise ValueError("invalid problem version")
    return c._read(p["system"])


def _reduce(p,basis):
    residual=dict(p)
    coeff={}
    for i in sorted(range(len(basis)),key=lambda i:max(basis[i]),reverse=True):
        charge_work(1)
        factor=residual.get(max(basis[i]),Fraction(0))
        if factor:
            c._add(residual,basis[i],-factor)
            coeff[(i,)]=factor
    return residual,coeff


def _extend(p,basis):
    residual,coeff=_reduce(p,basis)
    new=None
    if residual:
        scale=residual[max(residual)]
        new={a:v/scale for a,v in residual.items()}
        coeff[(len(basis),)]=scale
    return new,_encode(coeff)


def _coordinates(raw,basis):
    coeff=_decode(raw,1)
    out={}
    for (i,),v in coeff.items():
        if i>=len(basis):
            raise ValueError("coordinate out of range")
        c._add(out,basis[i],v)
    return out


def _linear(rows,m):
    components=[]
    for raw in rows:
        terms={}
        for (j,),v in _decode(raw,1).items():
            if j>=m:
                raise ValueError("action coordinate out of range")
            terms[tuple(int(i==j) for i in range(m))]=v
        components.append(_encode(terms))
    return c.polynomial_map(m,components)


def _certificate(p,state):
    n,_=_read(p)
    basis=state["basis"]
    if len(state["seed_rows"])!=len(p["seeds"]) or len(state["action_rows"])!=len(basis) or not basis:
        raise ValueError("observable space not closed")
    g=_linear(state["action_rows"],len(basis))
    h=t.bridge(n,len(basis),basis)
    return {"version":"observable-closure-certificate/v1","problem":_digest(p),
            "basis":basis,"seed_rows":state["seed_rows"],"action_rows":state["action_rows"],
            "linear_system":g,"bridge":h}


def _check(p,item):
    n,f=_read(p)
    fields={"version","problem","basis","seed_rows","action_rows","linear_system","bridge"}
    if type(item) is not dict or set(item)!=fields or item["problem"]!=_digest(p):
        raise ValueError("closure certificate binding mismatch")
    if _json(_certificate(p,item))!=_json(item):
        raise ValueError("closure certificate mismatch")
    basis=[]
    for raw in item["basis"]:
        h=_decode(raw,n)
        if not h or h[max(h)]!=1:
            raise ValueError("basis not normalized")
        residual,coeff=_reduce(h,basis)
        if residual!=h or coeff:
            raise ValueError("basis not independent in echelon order")
        basis.append(h)
    for seed,row in zip(p["seeds"],item["seed_rows"]):
        if _coordinates(row,basis)!=_decode(seed,n):
            raise ValueError("seed reconstruction mismatch")
    for h,row in zip(basis,item["action_rows"]):
        if _coordinates(row,basis)!=t._compose(h,f,n):
            raise ValueError("pullback closure mismatch")
    return basis


def verify(p,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            basis=_check(p,item)
            result={"status":"closure_checked","dimension":len(basis),
                    "assurance":"exact_polynomial_replay_not_kernel","certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def prove(p,item,memory,*,work_cap,check_cap):
    """Replay the derived nonconstant bridge through the existing kernel route.

    Seed spanning and independence remain exact Python checks, not kernel
    claims. Constant-only spaces are valid closure certificates, but do
    not qualify for the nonconstant bridge proof interface.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as grant:
        try:
            _check(p,item)
            source=item["linear_system"]
            bridge_item={"version":"linear-bridge-certificate/v1",
                         "source":_digest(source),"target":_digest(p["system"]),
                         "bridge":item["bridge"]}
            result=b.prove(memory,p["system"],source,bridge_item,
                           work_cap=work_cap,check_cap=check_cap)
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


class ObservableClosure:
    """Single trusted writer. Process one seed or basis image per step."""
    def __init__(self,memory,p):
        self.db=memory.db
        self.problem=json.loads(_json(p))
        self.n,self.f=_read(self.problem)
        self.project=_digest(p)
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        self.db.execute("""CREATE TABLE IF NOT EXISTS observable_closure_project
            (id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        state={"basis":[],"seed_rows":[],"action_rows":[]}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO observable_closure_project VALUES (?,?,?)",
                            (self.project,_json(state),_digest(state)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT state,checksum FROM observable_closure_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing observable checkpoint")
        state=json.loads(row[0])
        if (_digest(state)!=row[1] or set(state)!={"basis","seed_rows","action_rows"}
                or any(type(v) is not list for v in state.values())
                or len(state["seed_rows"])>len(self.problem["seeds"])
                or len(state["action_rows"])>len(state["basis"])):
            raise ValueError("invalid observable checkpoint")
        return state,row[1]

    def snapshot(self):
        s,_=self._load()
        return {"project":self.project,"dimension":len(s["basis"]),
                "seeds_processed":len(s["seed_rows"]),"images_processed":len(s["action_rows"]),
                "closed":len(s["seed_rows"])==len(self.problem["seeds"]) and
                         len(s["action_rows"])==len(s["basis"])}

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
            try:
                charge_work(1)
                s,previous=self._load()
                basis=[_decode(raw,self.n) for raw in s["basis"]]
                if len(s["seed_rows"])<len(self.problem["seeds"]):
                    kind="seed"
                    p=_decode(self.problem["seeds"][len(s["seed_rows"])],self.n)
                elif len(s["action_rows"])<len(basis):
                    kind="action"
                    p=t._compose(basis[len(s["action_rows"])],self.f,self.n)
                else:
                    kind=None
                if kind is not None:
                    new,row=_extend(p,basis)
                    if new is not None:
                        s["basis"].append(_encode(new))
                    s[kind+"_rows"].append(row)
                closed=(len(s["seed_rows"])==len(self.problem["seeds"]) and
                        len(s["action_rows"])==len(s["basis"]))
                item=_certificate(self.problem,s) if closed else None
                if item is not None:
                    _check(self.problem,item)
                if kind is not None:
                    with self.db:
                        cur=self.db.execute("UPDATE observable_closure_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(s),_digest(s),self.project,previous))
                        if cur.rowcount!=1:
                            raise ValueError("observable checkpoint changed")
                result={"status":"closed" if closed else "progress",
                        "kind":kind,"dimension":len(s["basis"]),"certificate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {**result,"usage":usage}
