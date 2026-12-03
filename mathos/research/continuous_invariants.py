"""Exact polynomial first integrals of autonomous rational polynomial ODEs.

Discover nonconstant P with Lie_F(P)=0 by incremental rational elimination.
Independent replay differentiates P by coordinate, then multiplies by F.
No configured degree ceiling; absence at a finite prefix is not global absence.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.operator_algebra import _encode, _decode, _primitive
from mathos.research.rational_operator_trace import _RationalGraph
from mathos.research.polynomial_conservation import polynomial_map, _add, _mul, _next


def vector_field(dimension, components):
    raw = polynomial_map(dimension, components)
    raw["version"] = "rational-polynomial-vector-field/v1"
    return raw


def _read(problem):
    if type(problem) is not dict or set(problem) != {"version", "dimension", "components"}:
        raise ValueError("invalid polynomial vector field")
    n = problem["dimension"]
    if _json(vector_field(n, problem["components"])) != _json(problem):
        raise ValueError("invalid vector field version")
    return n, [_decode(raw, n) for raw in problem["components"]]


def _column(m, components, n):
    """Sparse monomial Lie derivative, used only by discovery."""
    out = {}
    for i, power in enumerate(m):
        charge_work(n+1)
        if power:
            reduced = list(m)
            reduced[i] -= 1
            for a, v in components[i].items():
                charge_work(n+1)
                key = tuple(x+y for x,y in zip(reduced, a))
                _add(out, {key: v*power})
    return out


def _partial(p, i):
    out = {}
    for m, v in p.items():
        charge_work(len(m)+1)
        if m[i]:
            a = list(m)
            a[i] -= 1
            out[tuple(a)] = v*m[i]
    return out


def lie_derivative(problem, polynomial):
    """Exact sparse encoded Lie derivative, including zero and constants."""
    n, f = _read(problem)
    charge_work(len(polynomial)+1)
    p = _decode(polynomial, n)
    out = {}
    for i, fi in enumerate(f):
        _add(out, _mul(_partial(p, i), fi))
    return _encode(out)


def candidate(problem, p):
    n, _ = _read(problem)
    charge_work(len(p)+1)
    q = _decode(p, n)
    if not q or (0,)*n in q:
        raise ValueError("nonconstant polynomial without constant term required")
    return {"version": "continuous-first-integral/v1", "problem": _digest(problem),
            "polynomial": p}


def _check(problem, item):
    n, components = _read(problem)
    if type(item) is not dict or set(item) != {"version", "problem", "polynomial"}:
        raise ValueError("invalid continuous integral certificate")
    if _json(candidate(problem, item["polynomial"])) != _json(item):
        raise ValueError("certificate binding mismatch")
    p = _decode(item["polynomial"], n)
    # Independent of discovery columns and checkpoint/elimination history.
    total = {}
    for i, fi in enumerate(components):
        _add(total, _mul(_partial(p, i), fi))
    if total:
        raise ValueError("nonzero Lie derivative")
    return p, components

def verify(problem,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as allowance:
        try:
            _check(problem,item)
            result={"status":"invariant_checked","assurance":"exact_polynomial_replay_not_kernel",
                    "problem":_digest(problem),"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,KeyError,TypeError,ArithmeticError,IndexError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=allowance.snapshot()
    return {**result,"usage":usage}


def _reduce(m,components,rows,n):
    image=_column(m,components,n)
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


def _graph(problem, item):
    p, components = _check(problem, item)
    g = _RationalGraph(problem["dimension"])
    # Retain unexpanded products, not the already-cancelled zero polynomial.
    terms = [g.mul(g.polynomial(_partial(p, i)), g.polynomial(fi))
             for i, fi in enumerate(components)]
    return g.equality(g.sum(terms), g.integer(0))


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
                raise ValueError("Lie derivative goal replay mismatch")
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


class ContinuousInvariantResearch:
    """Trusted single-writer incremental search, one durable monomial per step."""
    def __init__(self,memory,problem):
        self.memory,self.db=memory,memory.db
        self.problem=json.loads(_json(problem))
        self.n,self.components=_read(self.problem)
        self.project=_digest({"version":"continuous-invariant-research/v1","problem":self.problem})
        if self.db.in_transaction:
            raise ValueError("idle memory required")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS continuous_invariant_project (
            id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS continuous_invariant_candidate (
            project TEXT NOT NULL,seq INTEGER NOT NULL,body TEXT NOT NULL,
            PRIMARY KEY(project,seq));
        """)
        state={"next":[0]*(self.n-1)+[1],"rows":[],"steps":0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO continuous_invariant_project VALUES (?,?,?)",
                            (self.project,_json(state),_digest(state)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle memory required")
        row=self.db.execute("SELECT state,checksum FROM continuous_invariant_project WHERE id=?",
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
        count=self.db.execute("SELECT COUNT(*) FROM continuous_invariant_candidate WHERE project=?",
                              (self.project,)).fetchone()[0]
        return {"project":self.project,"next":state["next"],"steps":state["steps"],
                "rank":len(state["rows"]),"candidate_count":count}

    def candidates(self):
        """Historical candidate data; verify or prove before use."""
        for raw, in self.db.execute("SELECT body FROM continuous_invariant_candidate WHERE project=? ORDER BY seq",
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
                    changed=self.db.execute("UPDATE continuous_invariant_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(state),_digest(state),self.project,previous)).rowcount
                    if changed!=1:
                        raise ValueError("checkpoint changed")
                    if item is not None:
                        self.db.execute("INSERT INTO continuous_invariant_candidate VALUES (?,?,?)",
                                        (self.project,state["steps"],_json(item)))
                result={"status":"candidate" if item is not None else "progress",
                        "monomial":list(m),"candidate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=allowance.snapshot()
        return {**result,"usage":usage}
