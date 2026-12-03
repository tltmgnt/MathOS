"""Constant-coefficient differential relations of polynomial observables.

For D = Lie_F, incrementally eliminate P, DP, D^2P, ... over Q.
A first dependency yields an annihilating polynomial in D. This is a
univariate constant-coefficient fragment, not general differential algebra.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import continuous_invariants as c
from mathos.research.operator_algebra import _decode, _encode, _primitive
from mathos.research.polynomial_conservation import _add
from mathos.research.rational_operator_trace import _RationalGraph


def problem(field, observable):
    n, _ = c._read(field)
    charge_work(len(observable)+1)
    if not _decode(observable, n):
        raise ValueError("nonzero observable required")
    return json.loads(_json({"version":"differential-relation-problem/v1",
                             "field":field,"observable":observable}))


def _read(p):
    if type(p) is not dict or set(p)!={"version","field","observable"}:
        raise ValueError("invalid differential relation problem")
    if _json(problem(p["field"],p["observable"]))!=_json(p):
        raise ValueError("invalid problem binding")
    n,f=c._read(p["field"])
    return n,f,_decode(p["observable"],n)


def _relation(raw):
    charge_work(len(raw)+1)
    a=_decode(raw,1)
    if not a or max(a)[0]<1:
        raise ValueError("positive order operator required")
    if _encode({k:Fraction(v) for k,v in _primitive(a).items()})!=raw:
        raise ValueError("primitive integer operator with positive leading coefficient required")
    return a


def candidate(p,operator):
    _read(p)
    _relation(operator)
    return {"version":"differential-relation-certificate/v1",
            "problem":_digest(p),"operator":operator}


def _check(p,item):
    n,_,image=_read(p)
    if type(item) is not dict or set(item)!={"version","problem","operator"}:
        raise ValueError("invalid differential relation certificate")
    if _json(candidate(p,item["operator"]))!=_json(item):
        raise ValueError("certificate binding mismatch")
    coefficients=_relation(item["operator"])
    total={}
    terms=[]
    for k in range(max(coefficients)[0]+1):
        charge_work(1)
        if (k,) in coefficients:
            a=coefficients[(k,)]
            _add(total,image,a)
            terms.append((a,image))
        if k<max(coefficients)[0]:
            image=_decode(c.lie_derivative(p["field"],_encode(image)),n)
    if total:
        raise ValueError("nonzero differential relation")
    return terms


def verify(p,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            _check(p,item)
            result={"status":"relation_checked","assurance":"exact_polynomial_replay_not_kernel",
                    "order":max(_relation(item["operator"]))[0],"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def _graph(problem,item):
    terms=_check(problem,item)
    g=_RationalGraph(problem["field"]["dimension"])
    return g.equality(g.sum([g.mul(g.rational(a),g.polynomial(q)) for a,q in terms]),
                      g.integer(0))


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
                raise ValueError("differential relation goal replay mismatch")
            result={"status":"kernel_checked","proof":rid,"goal":claim["id"],
                    "certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except ReplayFailure as exc:
            result={"status":"deferred","reason":"checker_"+str(exc.report.get("status","unknown")),
                    "diagnostic":exc.report.get("diagnostic","")}
        except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _advance(image,f,n):
    # Discovery uses monomial columns; replay uses coordinate derivatives.
    out={}
    for m,v in image.items():
        charge_work(1)
        _add(out,c._column(m,f,n),v)
    return out


def _reduce(image,k,rows,n):
    residual=dict(image)
    combo={(k,):Fraction(1)}
    for row in rows:
        charge_work(1)
        factor=residual.get(tuple(row["pivot"]),Fraction(0))
        if factor:
            _add(residual,_decode(row["image"],n),-factor)
            _add(combo,_decode(row["combo"],1),-factor)
    if not residual:
        return None,_encode({a:Fraction(v) for a,v in _primitive(combo).items()})
    pivot=max(residual)
    scale=residual[pivot]
    return {"pivot":list(pivot),
            "image":_encode({a:v/scale for a,v in residual.items()}),
            "combo":_encode({a:v/scale for a,v in combo.items()})},None


class DifferentialRelationResearch:
    """Persistent first-dependence search; one derivative column per step."""
    def __init__(self,memory,p):
        self.db=memory.db
        self.problem=json.loads(_json(p))
        self.n,self.f,seed=_read(self.problem)
        self.project=_digest(self.problem)
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        self.db.execute("""CREATE TABLE IF NOT EXISTS differential_relation_project
            (id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        state={"order":0,"image":_encode(seed),"rows":[],"certificate":None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO differential_relation_project VALUES (?,?,?)",
                            (self.project,_json(state),_digest(state)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT state,checksum FROM differential_relation_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing differential relation checkpoint")
        s=json.loads(row[0])
        if (_digest(s)!=row[1] or set(s)!={"order","image","rows","certificate"}
                or type(s["order"]) is not int or s["order"]<0
                or type(s["rows"]) is not list or len(s["rows"])!=s["order"]
                or type(s["image"]) is not list):
            raise ValueError("invalid differential relation checkpoint")
        return s,row[1]

    def snapshot(self):
        s,_=self._load()
        return {"project":self.project,"order":s["order"],"rank":len(s["rows"]),
                "closed":s["certificate"] is not None}

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
            try:
                charge_work(1)
                s,previous=self._load()
                k=s["order"]
                item=s["certificate"]
                if item is not None:
                    _check(self.problem,item)
                else:
                    charge_work(len(s["image"])+1)
                    image=_decode(s["image"],self.n)
                    row,operator=_reduce(image,k,s["rows"],self.n)
                    if row is None:
                        item=candidate(self.problem,operator)
                        _check(self.problem,item)
                        s["certificate"]=item
                    else:
                        s["rows"].append(row)
                        s["rows"].sort(key=lambda r:tuple(r["pivot"]),reverse=True)
                        s["image"]=_encode(_advance(image,self.f,self.n))
                        s["order"]+=1
                    with self.db:
                        cur=self.db.execute("UPDATE differential_relation_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(s),_digest(s),self.project,previous))
                        if cur.rowcount!=1:
                            raise ValueError("differential relation checkpoint changed")
                result={"status":"closed" if item is not None else "progress",
                        "processed_order":k,"certificate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {**result,"usage":usage}
