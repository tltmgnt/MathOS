"""Automatic minimal mixed coordinate-difference invariants.

For a nonnegative-coefficient polynomial, a mixed forward difference
is nonzero exactly when some support monomial dominates its order
vector. Explore the finite downward-closed nonzero region and its
minimal positive boundary. Every boundary conjecture is independently
checked by a full binomial stencil and a separate Mathlib replay.
"""
import json
from itertools import product
from math import comb, prod

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.higher_difference import _base, _pack, _unpack, _shift, _add_scaled


def _problem(universe, root):
    u = nat._read(universe)
    if u["variables"] < 1 or type(root) is not int or not 0 <= root < len(u["nodes"]):
        raise ValueError("positive-dimensional polynomial and valid root required")
    return u


def _identity(u, root):
    return _digest({"universe": u, "root": root})


def _valid_order(alpha, dimensions):
    return (type(alpha) is list and len(alpha) == dimensions
            and all(type(x) is int and x >= 0 for x in alpha) and any(alpha))


def _nonzero(poly, alpha):
    for m in poly:
        charge_work(len(alpha))
        if all(a <= e for a, e in zip(alpha, m)):
            return True
    return False


def _predecessors(alpha):
    for i, a in enumerate(alpha):
        if a:
            pred = list(alpha)
            pred[i] -= 1
            if any(pred):
                yield pred


def _stencil_terms(alpha):
    charge_work(sum(a+1 for a in alpha))
    for offset in product(*(range(a+1) for a in alpha)):
        charge_work(len(alpha)+1)
        c = prod(comb(a, j) for a, j in zip(alpha, offset))
        if (sum(alpha)-sum(offset)) % 2:
            c = -c
        yield offset, c


def _mixed_stencil(poly, alpha):
    out = {}
    for offset, c in _stencil_terms(alpha):
        _add_scaled(out, _shift(poly, offset), c)
    return out


def verify_mixed(universe, root, candidate):
    """Independent direct expansion; check minimality among positive orders."""
    u = _problem(universe, root)
    if (type(candidate) is not dict or set(candidate) != {"version", "problem", "order"}
            or candidate["version"] != "mixed-invariant/v1"
            or candidate["problem"] != _identity(u, root)
            or not _valid_order(candidate["order"], u["variables"])):
        return False
    alpha = candidate["order"]
    poly = _base(u, root)
    for i, a in enumerate(alpha):
        if a > max((m[i] for m in poly), default=0)+1:
            return False
    return (not _mixed_stencil(poly, alpha)
            and all(_mixed_stencil(poly, pred) for pred in _predecessors(alpha)))


def mixed_graph(universe, root, candidate):
    """Exact universally quantified Nat equality of the two stencil halves."""
    u = _problem(universe, root)
    if not verify_mixed(u, root, candidate):
        raise ValueError("invalid mixed invariant")
    nodes = []
    def emit(op, **kw):
        charge_work(1)
        nodes.append({"op": op, **kw})
        return len(nodes)-1
    variables = [emit("var", index=i) for i in range(u["variables"])]
    positive, negative = [], []
    for offset, coefficient in _stencil_terms(candidate["order"]):
        shifted = [emit("add", left=v, right=emit("nat", value=h)) if h else v
                   for v,h in zip(variables, offset)]
        refs = []
        for n in u["nodes"]:
            op = n["op"]
            term = (shifted[n["index"]] if op == "var" else
                    emit("nat", value=n["value"]) if op == "nat" else
                    emit(op, left=refs[n["left"]], right=refs[n["right"]]))
            refs.append(term)
        term = refs[root]
        if abs(coefficient) != 1:
            term = emit("mul", left=emit("nat", value=abs(coefficient)), right=term)
        (positive if coefficient > 0 else negative).append(term)
    def total(terms):
        while len(terms) > 1:
            terms = [emit("add", left=terms[i], right=terms[i+1])
                     if i+1 < len(terms) else terms[i] for i in range(0,len(terms),2)]
        return terms[0] if terms else emit("nat", value=0)
    left, right = total(positive), total(negative)
    extended = nat.universe(u["variables"], nodes)
    graph = nat.graph(extended, nat.law(extended, ["eq", left, right]), profile=MATHLIB_PROFILE)
    for n in graph["nodes"]:
        if n["op"] == "const" and n["name"] in ("Nat.add", "Nat.mul"):
            n["name"] = {"Nat.add": "HAdd.hAdd", "Nat.mul": "HMul.hMul"}[n["name"]]
    _contract(MATHLIB_PROFILE, graph)
    return graph


class MixedInvariantResearch:
    """Indexed persistent boundary search and independent invariant proof jobs.

    Automatically seed all coordinate axes, extend nonzero operators by
    unit vectors, and stop expanding at annihilators. Each atomic transition
    is durable. There is no configured degree, dimension or order ceiling.
    This is a finite boundary for a supplied polynomial, not arbitrary
    invariant synthesis. Historical verification is not a fresh replay.
    """
    def __init__(self, memory, universe, root):
        self.memory, self.db = memory, memory.db
        self.u, self.root = _problem(universe, root), root
        self.problem = _identity(self.u, root)
        self.project = _digest({"schema": "mixed-invariant-research/v1", "problem": self.problem})
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS mixed_invariant_project(
          project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mixed_invariant_job(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          alpha TEXT NOT NULL, status TEXT NOT NULL, proof TEXT,
          UNIQUE(project,alpha));
        CREATE INDEX IF NOT EXISTS mixed_invariant_pending
          ON mixed_invariant_job(project,status,seq);
        """)
        state = {"poly": None, "rounds": 0, "steps": 0}
        with self.db:
            created = self.db.execute("INSERT OR IGNORE INTO mixed_invariant_project VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state))).rowcount
            if created:
                for i in range(self.u["variables"]):
                    self._enqueue([int(j == i) for j in range(self.u["variables"])])
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("mixed invariant research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM mixed_invariant_project WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing invariant checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) != {"poly","rounds","steps"}
                or any(type(state[k]) is not int or state[k] < 0 for k in ("rounds","steps"))):
            raise ValueError("invalid invariant checkpoint")
        if state["poly"] is not None:
            _unpack(state["poly"], self.u["variables"])
        return state, row[1]

    def _write(self, state, previous):
        checksum = _digest(state)
        changed = self.db.execute(
            "UPDATE mixed_invariant_project SET state=?,checksum=? WHERE project=? AND checksum=?",
            (json.dumps(state), checksum, self.project, previous)).rowcount
        if changed != 1:
            raise ValueError("invariant checkpoint changed")
        return checksum

    def _enqueue(self, alpha):
        self.db.execute("INSERT OR IGNORE INTO mixed_invariant_job(project,alpha,status) VALUES(?,?,?)",
                        (self.project, json.dumps(alpha), "frontier"))

    def _head(self, status):
        row = self.db.execute("SELECT seq,alpha,proof FROM mixed_invariant_job "
                              "WHERE project=? AND status=? ORDER BY seq LIMIT 1",
                              (self.project,status)).fetchone()
        if row is None:
            return None
        seq, raw, proof = row
        alpha = json.loads(raw)
        if not _valid_order(alpha,self.u["variables"]) or json.dumps(alpha) != raw:
            raise ValueError("invalid invariant job")
        return seq, alpha, proof

    def _candidate(self, alpha):
        return {"version":"mixed-invariant/v1","problem":self.problem,"order":alpha}

    def _replay(self, proof, goal):
        claim = _contract(MATHLIB_PROFILE, goal)
        item = self.memory.replay(proof)
        if (item["record"]["graph"] != goal or item["record"]["profile"] != MATHLIB_PROFILE
                or item["evidence"].get("status") != "kernel_checked"
                or any(item["evidence"].get(k) != v for k,v in claim.items())):
            raise ValueError("mixed invariant replay mismatch")
        return {"status":"kernel_checked","goal":claim["id"],"proof":proof}

    def candidates(self):
        """Historical candidates and records, not current evidence."""
        for raw,status,proof in self.db.execute(
                "SELECT alpha,status,proof FROM mixed_invariant_job WHERE project=? "
                "AND status IN ('candidate','verified','rejected') ORDER BY seq",(self.project,)):
            yield {"candidate":self._candidate(json.loads(raw)), "status":status,"proof":proof}

    def snapshot(self):
        state, _ = self._load()
        counts = dict(self.db.execute("SELECT status,COUNT(*) FROM mixed_invariant_job "
                                     "WHERE project=? GROUP BY status",(self.project,)))
        return {"project":self.project,"rounds":state["rounds"],"steps":state["steps"],
                "frontier":counts.get("frontier",0),"pending":counts.get("candidate",0),
                "verified_history":counts.get("verified",0),"rejected":counts.get("rejected",0)}

    def advance(self, *, work_cap, check_cap, mode="auto"):
        if mode not in ("auto","discover","verify"):
            raise ValueError("invalid invariant phase")
        state, previous = self._load()
        state["rounds"] += 1
        result = {"status":"deferred","reason":"resource_limit"}
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                if state["poly"] is None:
                    state["poly"] = _pack(_base(self.u,self.root))
                    with self.db:
                        previous = self._write(state,previous)
                poly = _unpack(state["poly"],self.u["variables"])
                while True:
                    frontier = self._head("frontier") if mode != "verify" else None
                    pending = self._head("candidate") if mode != "discover" else None
                    can_check = allowance.snapshot()["checker_calls"] < check_cap
                    if pending and can_check and (not frontier or state["steps"]%2):
                        charge_work(1)
                        seq,alpha,proof = pending
                        goal = mixed_graph(self.u,self.root,self._candidate(alpha))
                        try:
                            if proof is None:
                                proof = self.memory.admit(goal,{"kind":"strategy","strategy":"ring"},
                                                          profile=MATHLIB_PROFILE)
                                with self.db:
                                    self.db.execute("UPDATE mixed_invariant_job SET proof=? WHERE seq=?",
                                                    (proof,seq))
                            result = {**self._replay(proof,goal),"order":alpha}
                            status = "verified"
                        except ReplayFailure as exc:
                            if exc.report.get("status") != "rejected":
                                raise
                            status = "rejected"
                            result = {"status":"candidate_rejected","order":alpha}
                        except ValueError:
                            status = "rejected"
                            result = {"status":"invalid_or_quarantined","order":alpha}
                        state["steps"] += 1
                        with self.db:
                            self.db.execute("UPDATE mixed_invariant_job SET status=? WHERE seq=?",
                                            (status,seq))
                            previous = self._write(state,previous)
                        break
                    elif frontier:
                        charge_work(1)
                        seq,alpha,_ = frontier
                        children = []
                        if _nonzero(poly,alpha):
                            status = "expanded"
                            for i in range(len(alpha)):
                                charge_work(len(alpha))
                                child = list(alpha)
                                child[i] += 1
                                children.append(child)
                        elif all(_nonzero(poly,pred) for pred in _predecessors(alpha)):
                            status = "candidate"
                        else:
                            status = "dominated"
                        state["steps"] += 1
                        with self.db:
                            self.db.execute("UPDATE mixed_invariant_job SET status=? WHERE seq=?",
                                            (status,seq))
                            for child in children:
                                self._enqueue(child)
                            previous = self._write(state,previous)
                    else:
                        result = ({"status":"deferred","reason":"no_checker_allowance"}
                                  if pending else {"status":"phase_exhausted"})
                        break
            except ResourceLimitError:
                result = {"status":"deferred","reason":"resource_limit"}
            except ReplayFailure as exc:
                result = {"status":"deferred","reason":"checker_"+exc.report.get("status","unknown")}
            except ValueError:
                result = {"status":"deferred","reason":"invalid_input_or_replay"}
            with self.db:
                self._write(state,previous)
            usage = allowance.snapshot()
        return {**self.snapshot(),"result":result,"usage":usage}

    def replay(self, candidate, *, work_cap, check_cap):
        """Fresh replay of a previously verified invariant, never cached status."""
        if not _valid_order(candidate.get("order"),self.u["variables"]):
            raise ValueError("invalid invariant order")
        with limit_discovery_cost(work_cap=work_cap,check_cap=check_cap) as allowance:
            try:
                goal = mixed_graph(self.u,self.root,candidate)
                row = self.db.execute("SELECT proof FROM mixed_invariant_job WHERE project=? "
                                      "AND alpha=? AND status='verified'",
                                      (self.project,json.dumps(candidate["order"]))).fetchone()
                if row is None or row[0] is None:
                    raise ValueError("no verified invariant record")
                result = self._replay(row[0],goal)
            except ResourceLimitError:
                result = {"status":"deferred","reason":"resource_limit"}
            except (ReplayFailure,ValueError):
                result = {"status":"deferred","reason":"replay_unavailable_or_invalid"}
            usage = allowance.snapshot()
        return {**result,"usage":usage}
