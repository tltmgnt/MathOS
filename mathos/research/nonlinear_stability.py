"""Strict polynomial dissipation certificates and quantitative energy bounds.

For a checked global Lyapunov function V, verify -L_F V >= beta V^power
with beta > 0 and positive integer power. The analytic comparison
argument is documented, not a kernel-checked trajectory theorem.
"""
import json
from fractions import Fraction

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import continuous_invariants as c
from mathos.research import lyapunov_synthesis as l
from mathos.research.operator_algebra import _decode, _encode
from mathos.research.polynomial_conservation import _add, _mul
from mathos.research.rational_operator_trace import _RationalGraph
from mathos.research.composed_operator_trace import bundle_graph


def _positive(raw):
    if type(raw) is not str:
        raise ValueError("canonical rational string required")
    q=Fraction(raw)
    if q<=0 or str(q)!=raw:
        raise ValueError("canonical positive rational required")
    return q


def _power(p,k,n):
    out={(0,)*n:Fraction(1)}
    while k:
        charge_work(1)
        if k%2:
            out=_mul(out,p)
        k//=2
        if k:
            p=_mul(p,p)
    return out


def _exponent(k):
    if type(k) is not int or k<1:
        raise ValueError("positive integer dissipation power required")
    return k


def _gap(field,v,beta,k):
    n=field["dimension"]
    d=_decode(c.lie_derivative(field,_encode(v)),n)
    out={}
    _add(out,d,-1)
    _add(out,_power(v,k,n),-beta)
    return out


def _check(field,item):
    fields={"version","field","lyapunov","rate","power","residual"}
    if (type(item) is not dict or set(item)!=fields
            or item["version"]!="strict-lyapunov/v1" or item["field"]!=_digest(field)):
        raise ValueError("stability certificate binding mismatch")
    v,f,_,_=l._check(field,item["lyapunov"])
    beta=_positive(item["rate"])
    k=_exponent(item["power"])
    squares=l._squares(item["residual"],field["dimension"])
    if _gap(field,v,beta,k)!=l._value(squares):
        raise ValueError("strict dissipation identity mismatch")
    return v,f,beta,k,squares


def certificate(field,lyapunov,rate,power,residual):
    item={"version":"strict-lyapunov/v1","field":_digest(field),
          "lyapunov":lyapunov,"rate":rate,"power":power,"residual":residual}
    _check(field,item)
    return json.loads(_json(item))


def verify(field,item,*,work_cap):
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            _,_,beta,k,_=_check(field,item)
            result={"status":"strict_dissipation_checked","assurance":"exact_sos_replay_not_kernel",
                    "rate":str(beta),"power":k,"certificate":_digest(item),
                    "comparison":"exponential_energy" if k==1 else "algebraic_energy"}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def obligations(field,item):
    v,f,beta,k,squares=_check(field,item)
    graphs=l.obligations(field,item["lyapunov"])
    g=_RationalGraph(field["dimension"])
    terms=[g.mul(g.polynomial(c._partial(v,i)),g.polynomial(fi)) for i,fi in enumerate(f)]
    # Keep the derivative, power and weighted squares separate in the goal.
    power=g.integer(1)
    base=g.polynomial(v)
    remaining=k
    while remaining:
        charge_work(1)
        if remaining%2:
            power=g.mul(power,base)
        remaining//=2
        if remaining:
            base=g.mul(base,base)
    rhs=g.sum([g.mul(g.rational(beta),power),l._graph_squares(g,squares)])
    graphs.append(g.equality(g.mul(g.integer(-1),g.sum(terms)),rhs))
    return graphs


def prove(memory,field,item,*,work_cap,check_cap):
    """Kernel replay of the three rational identities, not analytic inequalities."""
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
                raise ValueError("strict dissipation identity replay mismatch")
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


def _nonnegative(raw):
    if type(raw) is not str:
        raise ValueError("canonical rational string required")
    q=Fraction(raw)
    if q<0 or str(q)!=raw:
        raise ValueError("canonical nonnegative rational required")
    return q


def convergence_bound(field,item,initial_energy,time,*,work_cap):
    """Exact rational upper bound on V(t)^r and ||x(t)||^(2r).

    initial_energy is a caller-supplied upper bound for V(x(0)).
    For power=1, r=1 and exp(-beta*t) <= 1/(1+beta*t).
    Otherwise r=power-1 and the comparison formula is rational after
    raising to r. No numerical trajectory integration is performed.
    """
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            _,_,beta,k,_=_check(field,item)
            e,t=_nonnegative(initial_energy),_nonnegative(time)
            r=max(1,k-1)
            # Charge exponentiation cooperatively, not a hard bit-size bound.
            charge_work(r+1)
            er=e**r
            bound=er/(1+beta*t) if k==1 else er/(1+r*beta*t*er)
            result={"status":"comparison_bound_checked","power":r,"upper":str(bound),
                    "initial_energy_upper":str(e),"time":str(t),
                    "certificate":_digest(item),"assurance":"documented_analytic_comparison_not_kernel"}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def initial_energy(field,item,point,*,work_cap):
    """Evaluate V at a canonical rational initial point after fresh replay."""
    with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
        try:
            v,_,_,_,_=_check(field,item)
            n=field["dimension"]
            if type(point) is not list or len(point)!=n:
                raise ValueError("initial point dimension mismatch")
            coords=[]
            for raw in point:
                charge_work(1)
                if type(raw) is not str:
                    raise ValueError("canonical rational coordinate required")
                q=Fraction(raw)
                if str(q)!=raw:
                    raise ValueError("canonical rational coordinate required")
                coords.append(q)
            value=Fraction(0)
            for m,a in v.items():
                for q,k in zip(coords,m):
                    charge_work(k.bit_length()+1)
                    a*=q**k
                value+=a
            if value<0:
                raise ArithmeticError("checked energy evaluated negative")
            result={"status":"initial_energy_checked","energy":str(value),
                    "point":point,"certificate":_digest(item)}
        except ResourceLimitError:
            result={"status":"deferred","reason":"resource_limit"}
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AttributeError) as exc:
            result={"status":"rejected","reason":str(exc)}
        usage=grant.snapshot()
    return {**result,"usage":usage}


def problem(field,lyapunov,rates,*,power=1):
    l._check(field,lyapunov)
    _exponent(power)
    if type(rates) is not list or not rates:
        raise ValueError("nonempty finite rate roster required")
    values=[]
    for raw in rates:
        charge_work(1)
        values.append(_positive(raw))
    if len(set(values))!=len(values):
        raise ValueError("distinct rates required")
    return json.loads(_json({"version":"strict-dissipation-search/v1","field":field,
                            "lyapunov":lyapunov,"rates":[str(q) for q in sorted(values,reverse=True)],
                            "power":power}))


class StabilityResearch:
    """Persistent descending-rate search for a fixed V and dissipation power."""
    def __init__(self,memory,p):
        self.db=memory.db
        if type(p) is not dict or set(p)!={"version","field","lyapunov","rates","power"}:
            raise ValueError("invalid stability problem")
        self.problem=problem(p["field"],p["lyapunov"],p["rates"],power=p["power"])
        if _json(self.problem)!=_json(p):
            raise ValueError("noncanonical stability problem")
        self.project=_digest(p)
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        self.db.execute("""CREATE TABLE IF NOT EXISTS stability_project
            (id TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        s={"index":0,"certificate":None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO stability_project VALUES (?,?,?)",
                            (self.project,_json(s),_digest(s)))

    def _load(self):
        if self.db.in_transaction:
            raise ValueError("idle theorem memory required")
        row=self.db.execute("SELECT state,checksum FROM stability_project WHERE id=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing stability checkpoint")
        s=json.loads(row[0])
        if (_digest(s)!=row[1] or set(s)!={"index","certificate"}
                or type(s["index"]) is not int or not 0<=s["index"]<=len(self.problem["rates"])):
            raise ValueError("invalid stability checkpoint")
        return s,row[1]

    def snapshot(self):
        s,_=self._load()
        return {"project":self.project,"tested":s["index"],"total":len(self.problem["rates"]),
                "found":s["certificate"] is not None}

    def step(self,*,work_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=0) as grant:
            try:
                charge_work(1)
                s,previous=self._load()
                p=self.problem
                item=s["certificate"]
                if item is not None:
                    _check(p["field"],item)
                elif s["index"]<len(p["rates"]):
                    rate=p["rates"][s["index"]]
                    v,_,_,_=l._check(p["field"],p["lyapunov"])
                    gap=_gap(p["field"],v,_positive(rate),p["power"])
                    squares=l._fixed_gram(gap,p["field"]["dimension"])
                    if squares is not None:
                        item=certificate(p["field"],p["lyapunov"],rate,p["power"],l._pack(squares))
                        s["certificate"]=item
                    s["index"]+=1
                    with self.db:
                        cur=self.db.execute("UPDATE stability_project SET state=?,checksum=? WHERE id=? AND checksum=?",
                                            (_json(s),_digest(s),self.project,previous))
                        if cur.rowcount!=1:
                            raise ValueError("stability checkpoint changed")
                result={"status":"found" if item is not None else
                        ("exhausted" if s["index"]==len(p["rates"]) else "progress"),
                        "tested":s["index"],"certificate":item}
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            usage=grant.snapshot()
        return {**result,"usage":usage}
