"""Signed polynomial operator algebra via exact incremental elimination.

Coordinate forward differences commute. Explore their monomials in graded
lexicographic order, retaining independent images of a supplied polynomial.
Linear dependencies yield primitive integer annihilator relations.
This is the constant-coefficient coordinate-difference operator fragment,
not general differential/dynamical invariant discovery.
"""
import json
from fractions import Fraction
from math import gcd, lcm

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.higher_difference import _delta, _shift, _add_scaled, _pack, _unpack
from mathos.research.mixed_invariants import _stencil_terms


def signed_polynomial(variables, terms):
    """Canonical sparse signed polynomial; coefficients are Python integers."""
    if type(variables) is not int or variables < 1:
        raise ValueError("positive dimension required")
    out = {}
    for powers, coefficient in terms:
        if (len(powers) != variables or any(type(e) is not int or e < 0 for e in powers)
                or type(coefficient) is not int):
            raise ValueError("invalid signed monomial")
        key = tuple(powers)
        out[key] = out.get(key, 0) + coefficient
    return {"variables": variables, "terms": _pack(out)}


def _read(problem):
    if (type(problem) is not dict or set(problem) != {"variables","terms"}
            or type(problem["variables"]) is not int or problem["variables"] < 1):
        raise ValueError("invalid signed polynomial")
    return _unpack(problem["terms"], problem["variables"])


def _key(alpha):
    return sum(alpha), tuple(alpha)


def _encode(poly):
    return [[list(m),format(v.numerator,"x"),format(v.denominator,"x")]
            for m,v in sorted(poly.items()) if v]


def _decode(raw, dimension):
    poly = {tuple(m):Fraction(int(n,16),int(d,16)) for m,n,d in raw}
    if (any(len(m)!=dimension or any(type(e) is not int or e<0 for e in m) for m in poly)
            or _encode(poly)!=raw):
        raise ValueError("invalid elimination row")
    return poly


def _primitive(combo):
    scale = 1
    for v in combo.values():
        charge_work(1)
        scale = lcm(scale,v.denominator)
    integers = {m:int(v*scale) for m,v in combo.items() if v}
    common = 0
    for v in integers.values():
        common = gcd(common,abs(v))
    lead = max(integers,key=_key)
    sign = 1 if integers[lead]>0 else -1
    return {m:sign*v//common for m,v in integers.items()}


def _translation_stencil(relation):
    """Convert a polynomial in Delta to a polynomial in translation operators."""
    out = {}
    for alpha, coefficient in relation.items():
        for offset, c in _stencil_terms(alpha):
            charge_work(1)
            out[offset] = out.get(offset,0) + coefficient*c
            if not out[offset]:
                del out[offset]
    return out


def verify_relation(problem,candidate):
    """Independent direct translation expansion, not Gaussian elimination."""
    p = _read(problem)
    if (type(candidate) is not dict or set(candidate)!={"version","problem","operator"}
            or candidate["version"]!="difference-operator/v1"
            or candidate["problem"]!=_digest(problem)):
        return False
    try:
        relation = _unpack(candidate["operator"],problem["variables"])
        if not relation or _primitive({a:Fraction(c) for a,c in relation.items()})!=relation:
            return False
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        return False
    result = {}
    for offset,c in _translation_stencil(relation).items():
        _add_scaled(result,_shift(p,offset),c)
    return not result


def relation_graph(problem,candidate):
    """Universal Nat equality encoding the signed integer polynomial identity.

    Positive and negative contributions are separated, not truncated.
    Equality of the two Nat expressions is the exact zero relation in Int.
    """
    p = _read(problem)
    if not verify_relation(problem,candidate):
        raise ValueError("invalid operator relation")
    relation = _unpack(candidate["operator"],problem["variables"])
    nodes = []
    def emit(op,**kw):
        charge_work(1)
        nodes.append({"op":op,**kw})
        return len(nodes)-1
    def number(n):
        return emit("nat",value=n)
    def mul(a,b):
        return emit("mul",left=a,right=b)
    def power(x,k):
        acc = number(1)
        while k:
            charge_work(1)
            if k%2:
                acc = mul(acc,x)
            k //= 2
            if k:
                x = mul(x,x)
        return acc
    variables = [emit("var",index=i) for i in range(problem["variables"])]
    pos, neg = [], []
    for offset,c in sorted(_translation_stencil(relation).items()):
        shifted = [emit("add",left=v,right=number(h)) if h else v
                   for v,h in zip(variables,offset)]
        for m,b in sorted(p.items()):
            term = number(abs(c*b))
            for x,k in zip(shifted,m):
                if k:
                    term = mul(term,power(x,k))
            (pos if c*b>0 else neg).append(term)
    def total(terms):
        while len(terms)>1:
            terms = [emit("add",left=terms[i],right=terms[i+1])
                     if i+1<len(terms) else terms[i] for i in range(0,len(terms),2)]
        return terms[0] if terms else number(0)
    left,right = total(pos),total(neg)
    u = nat.universe(problem["variables"],nodes)
    g = nat.graph(u,nat.law(u,["eq",left,right]),profile=MATHLIB_PROFILE)
    for n in g["nodes"]:
        if n["op"]=="const" and n["name"] in ("Nat.add","Nat.mul"):
            n["name"]={"Nat.add":"HAdd.hAdd","Nat.mul":"HMul.hMul"}[n["name"]]
    _contract(MATHLIB_PROFILE,g)
    return g


def _image(p,alpha):
    out = dict(p)
    for i,k in enumerate(alpha):
        direction = [int(i==j) for j in range(len(alpha))]
        for _ in range(k):
            charge_work(1)
            out = _delta(out,direction)
            if not out:
                return {}
    return {m:Fraction(c) for m,c in out.items()}


def _reduce(p,alpha,rows,dimension):
    image,combo = _image(p,alpha),{alpha:Fraction(1)}
    # Rows are normalized at their largest lexicographic polynomial pivot.
    for row in rows:
        charge_work(1)
        pivot = tuple(row["pivot"])
        factor = image.get(pivot,0)
        if factor:
            _add_scaled(image,_decode(row["image"],dimension),-factor)
            _add_scaled(combo,_decode(row["combo"],dimension),-factor)
    if not image:
        return None,_primitive(combo)
    pivot = max(image)
    scale = image[pivot]
    return {"pivot":list(pivot),
            "image":_encode({m:v/scale for m,v in image.items()}),
            "combo":_encode({m:v/scale for m,v in combo.items()})},None


class OperatorAlgebraResearch:
    """Persistent independent-image frontier and annihilator proof jobs.

    A new independent column schedules its coordinate multiples. Leading
    monomials of dependencies prune their multiples. The polynomial image
    space is finite dimensional; no configured degree/order/round cap.
    Full ideal-generation completeness is not a kernel-checked claim.
    """
    def __init__(self,memory,problem):
        self.memory,self.db=memory,memory.db
        self.problem=json.loads(json.dumps(problem))
        self.p=_read(self.problem)
        self.dimension=self.problem["variables"]
        self.identity=_digest(self.problem)
        self.project=_digest({"schema":"operator-algebra/v1","problem":self.identity})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS operator_algebra(
          project TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        state={"queue":[[0]*self.dimension],"rows":[],"relations":[],"rounds":0,"steps":0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO operator_algebra VALUES(?,?,?)",
                            (self.project,json.dumps(state),_digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("operator research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row=self.db.execute("SELECT state,checksum FROM operator_algebra WHERE project=?",
                            (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing operator checkpoint")
        state=json.loads(row[0])
        if (_digest(state)!=row[1] or set(state)!={"queue","rows","relations","rounds","steps"}
                or any(type(state[k]) is not int or state[k]<0 for k in ("rounds","steps"))):
            raise ValueError("invalid operator checkpoint")
        return state,row[1]

    def _save(self,state,previous):
        self._idle()
        checksum=_digest(state)
        with self.db:
            changed=self.db.execute("UPDATE operator_algebra SET state=?,checksum=? "
                                    "WHERE project=? AND checksum=?",
                                    (json.dumps(state),checksum,self.project,previous)).rowcount
            if changed!=1:
                raise ValueError("operator checkpoint changed")
        return checksum

    def _discover(self,state):
        alpha=tuple(state["queue"][0])
        charge_work(1)
        for entry in state["relations"]:
            lead=max(_unpack(entry["candidate"]["operator"],self.dimension),key=_key)
            charge_work(self.dimension)
            if all(a>=b for a,b in zip(alpha,lead)):
                state["queue"]=state["queue"][1:]
                return
        row,relation=_reduce(self.p,alpha,state["rows"],self.dimension)
        if relation is not None:
            candidate={"version":"difference-operator/v1","problem":self.identity,
                       "operator":_pack(relation)}
            if not verify_relation(self.problem,candidate):
                raise ValueError("elimination candidate failed independent replay")
            state["relations"].append({"candidate":candidate,"proof":None,"status":"pending"})
            state["queue"]=state["queue"][1:]
        else:
            children=set(tuple(a) for a in state["queue"][1:])
            for i in range(self.dimension):
                charge_work(self.dimension)
                child=list(alpha)
                child[i]+=1
                children.add(tuple(child))
            state["rows"].append(row)
            # Elimination order is descending polynomial pivot; older rows
            # cannot contain a later larger pivot, and new rows were reduced.
            state["rows"].sort(key=lambda r:tuple(r["pivot"]),reverse=True)
            state["queue"]=[list(a) for a in sorted(children,key=_key)]

    def snapshot(self):
        state,_=self._load()
        return {"project":self.project,"rounds":state["rounds"],"steps":state["steps"],
                "frontier":len(state["queue"]),"rank":len(state["rows"]),
                "relations":state["relations"],
                "verified_history":sum(e["status"]=="verified" for e in state["relations"])}

    def _replay(self,proof,goal):
        claim=_contract(MATHLIB_PROFILE,goal)
        item=self.memory.replay(proof)
        if (item["record"]["graph"]!=goal or item["record"]["profile"]!=MATHLIB_PROFILE
                or item["evidence"].get("status")!="kernel_checked"
                or any(item["evidence"].get(k)!=v for k,v in claim.items())):
            raise ValueError("operator replay mismatch")
        return {"status":"kernel_checked","goal":claim["id"],"proof":proof}

    def advance(self,*,work_cap,check_cap,mode="auto"):
        if mode not in ("auto","discover","verify"):
            raise ValueError("invalid operator phase")
        state,previous=self._load()
        state["rounds"]+=1
        result={"status":"deferred","reason":"resource_limit"}
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                while True:
                    frontier=bool(state["queue"]) and mode!="verify"
                    pending=next((e for e in state["relations"] if e["status"]=="pending"),None) if mode!="discover" else None
                    can_check=allowance.snapshot()["checker_calls"]<check_cap
                    if pending is not None and can_check and (not frontier or state["steps"]%2):
                        goal=relation_graph(self.problem,pending["candidate"])
                        try:
                            if pending["proof"] is None:
                                pending["proof"]=self.memory.admit(goal,
                                    {"kind":"strategy","strategy":"ring"},profile=MATHLIB_PROFILE)
                                previous=self._save(state,previous)
                            result=self._replay(pending["proof"],goal)
                            pending["status"]="verified"
                        except ReplayFailure as exc:
                            if exc.report.get("status")!="rejected":
                                raise
                            pending["status"]="rejected"
                            result={"status":"candidate_rejected"}
                        state["steps"]+=1
                        previous=self._save(state,previous)
                        break
                    if frontier:
                        self._discover(state)
                        state["steps"]+=1
                        previous=self._save(state,previous)
                    else:
                        result=({"status":"deferred","reason":"no_checker_allowance"}
                                if pending is not None else {"status":"phase_exhausted"})
                        break
            except ResourceLimitError:
                pass
            except ReplayFailure as exc:
                result={"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
            except ValueError:
                result={"status":"deferred","reason":"invalid_input_or_replay"}
            self._save(state,previous)
            usage=allowance.snapshot()
        return {**self.snapshot(),"result":result,"usage":usage}

    def replay(self,candidate,*,work_cap,check_cap):
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                goal=relation_graph(self.problem,candidate)
                state,_=self._load()
                proof=next((e["proof"] for e in state["relations"]
                            if e["candidate"]==candidate and e["status"]=="verified"),None)
                if proof is None:
                    raise ValueError("no verified operator record")
                result=self._replay(proof,goal)
            except ResourceLimitError:
                result={"status":"deferred","reason":"resource_limit"}
            except (ReplayFailure,ValueError):
                result={"status":"deferred","reason":"replay_unavailable_or_invalid"}
            usage=allowance.snapshot()
        return {**result,"usage":usage}
