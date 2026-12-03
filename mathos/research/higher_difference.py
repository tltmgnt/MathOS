"""Resumable higher-order directional recurrence inference for polynomials.

Infer the first positive order k with (T_h - 1)^k p = 0, where T_h
translates the supplied multivariate natural polynomial by a nonnegative
integer vector h. Arithmetic is exact. The checker independently expands
the binomial stencil; Mathlib checks the exact universal equality with
positive and negative stencil coefficients placed on opposite sides.
No finite-sample inference or general sequence recurrence claim.
"""
import json
from math import comb

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import _trace


def _problem(universe, root, direction):
    u = nat._read(universe)
    if type(root) is not int or not 0 <= root < len(u["nodes"]):
        raise ValueError("invalid sequence root")
    if (type(direction) is not list or len(direction) != u["variables"]
            or any(type(h) is not int or h < 0 for h in direction)
            or not any(direction)):
        raise ValueError("nonzero nonnegative shift vector required")
    return u


def _pack(poly):
    return [[list(m), format(c, "x")] for m, c in sorted(poly.items()) if c]


def _unpack(raw, variables):
    poly = {tuple(m): int(c, 16) for m, c in raw}
    if (any(len(m) != variables or any(type(e) is not int or e < 0 for e in m)
            for m in poly) or _pack(poly) != raw):
        raise ValueError("invalid polynomial checkpoint")
    return poly


def _base(u, root):
    charge_work(len(u["nodes"]))
    return _trace(u)[root]


def _add_scaled(out, poly, scale):
    for m, c in poly.items():
        charge_work(1)
        out[m] = out.get(m, 0) + scale*c
        if not out[m]:
            del out[m]
    return out


def _shift(poly, direction):
    result = dict(poly)
    for axis, h in enumerate(direction):
        charge_work(1)
        if h == 0:
            continue
        out = {}
        for m, c in result.items():
            degree = m[axis]
            for e in range(degree+1):
                charge_work(1)
                k = m[:axis] + (e,) + m[axis+1:]
                out[k] = out.get(k, 0) + c*comb(degree, e)*h**(degree-e)
        result = {m: c for m, c in out.items() if c}
    return result


def _delta(poly, direction):
    return _add_scaled(_shift(poly, direction), poly, -1)


def _stencil(poly, direction, order):
    result = {}
    for j in range(order+1):
        charge_work(1)
        coefficient = (-1)**(order-j)*comb(order, j)
        _add_scaled(result, _shift(poly, [j*h for h in direction]), coefficient)
    return result


def verify_recurrence(universe, root, direction, candidate):
    """Check the exact bound problem, stencil and minimal positive order.

    Replay uses the direct binomial expansion, not the discovery cursor.
    Zero polynomials have minimal positive order one by convention.
    """
    u = _problem(universe, root, direction)
    if (type(candidate) is not dict or set(candidate) != {"version", "problem", "order"}
            or candidate["version"] != "directional-recurrence/v1"
            or candidate["problem"] != _digest({"universe": u, "root": root, "direction": direction})
            or type(candidate["order"]) is not int or candidate["order"] < 1):
        return False
    order = candidate["order"]
    poly = _base(u, root)
    # Degree along active variables bounds the annihilation order, not
    # the allowed input degree. Reject inflated certificates before work.
    degree = max((sum(e for e,h in zip(m,direction) if h) for m in poly), default=0)
    if order > degree+1:
        return False
    return (not _stencil(poly, direction, order)
            and (order == 1 or bool(_stencil(poly, direction, order-1))))


def recurrence_graph(universe, root, direction, candidate):
    """Render sum of positive stencil terms = sum of negative terms over Nat."""
    u = _problem(universe, root, direction)
    if not verify_recurrence(u, root, direction, candidate):
        raise ValueError("invalid recurrence candidate")
    nodes = []
    def emit(op, **kw):
        charge_work(1)
        nodes.append({"op": op, **kw})
        return len(nodes)-1
    variables = [emit("var", index=i) for i in range(u["variables"])]
    positive, negative = [], []
    order = candidate["order"]
    for j in range(order+1):
        shifted = []
        for axis, h in enumerate(direction):
            offset = j*h
            shifted.append(emit("add", left=variables[axis], right=emit("nat", value=offset))
                           if offset else variables[axis])
        refs = []
        for node in u["nodes"]:
            op = node["op"]
            if op == "var":
                term = shifted[node["index"]]
            elif op == "nat":
                term = emit("nat", value=node["value"])
            else:
                term = emit(op, left=refs[node["left"]], right=refs[node["right"]])
            refs.append(term)
        coefficient = comb(order, j)
        term = refs[root]
        if coefficient != 1:
            term = emit("mul", left=emit("nat", value=coefficient), right=term)
        (negative if (order-j)%2 else positive).append(term)
    def total(terms):
        # Pairwise sums avoid a needlessly deep left-associated chain.
        while len(terms) > 1:
            terms = [emit("add", left=terms[i], right=terms[i+1])
                     if i+1 < len(terms) else terms[i] for i in range(0,len(terms),2)]
        return terms[0] if terms else emit("nat", value=0)
    left, right = total(positive), total(negative)
    extended = nat.universe(u["variables"], nodes)
    graph = nat.graph(extended, nat.law(extended, ["eq", left, right]), profile=MATHLIB_PROFILE)
    for node in graph["nodes"]:
        if node["op"] == "const" and node["name"] in ("Nat.add", "Nat.mul"):
            node["name"] = {"Nat.add": "HAdd.hAdd", "Nat.mul": "HMul.hMul"}[node["name"]]
    _contract(MATHLIB_PROFILE, graph)
    return graph


class HigherDifferenceResearch:
    """Single-writer durable difference cursor and proof checkpoint.

    Each completed difference is persisted, with a separate candidate,
    admission and fresh replay checkpoint. A denied atomic difference
    can be retried with a larger allowance. No configured order ceiling.
    """
    def __init__(self, memory, universe, root, direction):
        self.memory, self.db = memory, memory.db
        self.u = _problem(universe, root, direction)
        self.root, self.direction = root, list(direction)
        self.problem = _digest({"universe": self.u, "root": root, "direction": self.direction})
        self.project = _digest({"schema": "higher-difference/v1", "problem": self.problem})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS higher_difference(
            project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL)""")
        state = {"order": 0, "polynomial": None, "candidate": None, "proof": None, "rounds": 0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO higher_difference VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("difference research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM higher_difference WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing difference checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) !=
                {"order","polynomial","candidate","proof","rounds"}
                or any(type(state[k]) is not int or state[k] < 0 for k in ("order","rounds"))
                or (state["proof"] is not None and type(state["proof"]) is not str)):
            raise ValueError("invalid difference checkpoint")
        if state["polynomial"] is not None:
            _unpack(state["polynomial"], self.u["variables"])
        return state, row[1]

    def _save(self, state, previous):
        self._idle()
        checksum = _digest(state)
        with self.db:
            changed = self.db.execute(
                "UPDATE higher_difference SET state=?,checksum=? WHERE project=? AND checksum=?",
                (json.dumps(state), checksum, self.project, previous)).rowcount
            if changed != 1:
                raise ValueError("difference checkpoint changed")
        return checksum

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "rounds": state["rounds"],
                "difference_order": state["order"], "candidate": state["candidate"],
                "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap):
        state, previous = self._load()
        state["rounds"] += 1
        result = {"status": "deferred", "reason": "resource_limit"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                if state["polynomial"] is None:
                    state["polynomial"] = _pack(_base(self.u, self.root))
                    previous = self._save(state, previous)
                while state["order"] == 0 or state["polynomial"]:
                    charge_work(1)
                    poly = _unpack(state["polynomial"], self.u["variables"])
                    successor = _delta(poly, self.direction)
                    state["polynomial"] = _pack(successor)
                    state["order"] += 1
                    previous = self._save(state, previous)
                if state["candidate"] is None:
                    candidate = {"version": "directional-recurrence/v1",
                                 "problem": self.problem, "order": state["order"]}
                    if not verify_recurrence(self.u, self.root, self.direction, candidate):
                        raise ValueError("difference candidate replay mismatch")
                    state["candidate"] = candidate
                    previous = self._save(state, previous)
                if check_cap == 0:
                    result = {"status": "conjecture"}
                else:
                    goal = recurrence_graph(self.u, self.root, self.direction, state["candidate"])
                    claim = _contract(MATHLIB_PROFILE, goal)
                    if state["proof"] is None:
                        state["proof"] = self.memory.admit(goal, {"kind": "strategy", "strategy": "ring"},
                                                          profile=MATHLIB_PROFILE)
                        previous = self._save(state, previous)
                    item = self.memory.replay(state["proof"])
                    if (item["record"]["graph"] != goal
                            or item["record"]["profile"] != MATHLIB_PROFILE
                            or item["evidence"].get("status") != "kernel_checked"
                            or any(item["evidence"].get(k) != v for k,v in claim.items())):
                        raise ValueError("difference proof replay mismatch")
                    result = {"status": "kernel_checked", "goal": claim["id"], "proof": state["proof"]}
            except ResourceLimitError:
                pass
            except ReplayFailure as exc:
                result = {"status": "candidate_rejected" if exc.report.get("status") == "rejected"
                          else "deferred", "reason": "checker_" + exc.report.get("status", "unknown")}
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            self._save(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "result": result, "usage": usage}
