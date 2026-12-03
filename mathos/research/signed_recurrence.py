"""Persistent exact signed polynomial antidifference discovery.

A Nat-indexed integer-valued finite sum can have a scaled polynomial
closed form with negative coefficients. Check the base and recurrence
by exact coefficient arithmetic, then require independent Mathlib replay.
No claim about convergence or arbitrary recursive sequences.
"""
import json
from fractions import Fraction
from math import comb, lcm

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research import nat_conjectures as nat
from mathos.research.symbolic_polynomials import _trace


def _problem(universe, summand):
    u = nat._read(universe)
    if u["variables"] != 1 or type(summand) is not int or not 0 <= summand < len(u["nodes"]):
        raise ValueError("one-variable summand required")
    return u


def _encode(poly):
    return [[k, format(v.numerator, "x"), format(v.denominator, "x")]
            for k, v in sorted(poly.items()) if v]


def _decode(raw):
    out = {k: Fraction(int(n, 16), int(d, 16)) for k, n, d in raw}
    if any(type(k) is not int or k < 0 for k in out) or _encode(out) != raw:
        raise ValueError("noncanonical polynomial checkpoint")
    return out


def _difference(q):
    out = {}
    for power, coefficient in q.items():
        for j in range(power):
            charge_work(1)
            out[j] = out.get(j, 0) + coefficient * comb(power, j)
    return {k: v for k, v in out.items() if v}


def _polynomial(u, p):
    charge_work(len(u["nodes"]))
    return {m[0]: c for m, c in _trace(u)[p].items() if c}


def verify_candidate(universe, summand, candidate):
    """Independent arithmetic replay of the base and signed recurrence."""
    u = _problem(universe, summand)
    if (type(candidate) is not dict or set(candidate) !=
            {"version", "problem", "scale", "coefficients"}
            or candidate["version"] != "signed-antidifference/v1"
            or candidate["problem"] != _digest({"universe": u, "summand": summand})
            or type(candidate["scale"]) is not int or candidate["scale"] <= 0):
        return False
    try:
        q = {k: int(v, 16) for k, v in candidate["coefficients"]}
        if (any(type(k) is not int or k <= 0 or not v for k, v in q.items())
                or [[k, format(v, "x")] for k, v in sorted(q.items())]
                != candidate["coefficients"]):
            return False
    except (ValueError, TypeError, KeyError):
        return False
    p = _polynomial(u, summand)
    return _difference(q) == {k: v * candidate["scale"] for k, v in p.items()}


def signed_sum_graph(universe, summand, candidate):
    """Exact goal: k * sum_{i<n} p(i) = Q(n), with values in Int."""
    u = _problem(universe, summand)
    if not verify_candidate(u, summand, candidate):
        raise ValueError("invalid signed recurrence")
    nodes = []
    def emit(op, **kw):
        charge_work(1 + len(kw.get("args", ())))
        nodes.append({"op": op, **kw})
        return len(nodes)-1
    nat_type = emit("const", name="Nat")
    int_type = emit("const", name="Int")
    cast = emit("const", name="Nat.cast")
    add = emit("const", name="HAdd.hAdd")
    mul = emit("const", name="HMul.hMul")
    neg = emit("const", name="Neg.neg")
    def to_int(term):
        return emit("ascribe", left=emit("app", fn=cast, args=[term]), right=int_type)
    def integer(value):
        term = to_int(emit("nat", value=abs(value)))
        if value < 0:
            term = emit("app", fn=neg, args=[term])
        return term
    def binary(fn, a, b):
        return emit("app", fn=fn, args=[a, b])
    n, i = emit("var", binder=0), emit("var", binder=1)
    ni, ii = to_int(n), to_int(i)
    terms = []
    for node in u["nodes"]:
        op = node["op"]
        term = (ii if op == "var" else integer(node["value"]) if op == "nat"
                else binary(add if op == "add" else mul,
                            terms[node["left"]], terms[node["right"]]))
        terms.append(term)
    q = integer(0)
    coefficients = {k: int(v, 16) for k, v in candidate["coefficients"]}
    for power in reversed(range(max(coefficients, default=0)+1)):
        q = binary(mul, q, ni)
        if power in coefficients:
            q = binary(add, q, integer(coefficients[power]))
    fn = emit("lambda", binder=1, domain=nat_type, body=terms[summand])
    range_fn = emit("const", name="Finset.range")
    bound = emit("app", fn=range_fn, args=[n])
    total = binary(emit("const", name="Finset.sum"), bound, fn)
    lhs = binary(mul, integer(candidate["scale"]), total)
    eq = emit("eq", left=lhs, right=q)
    root = emit("forall", binder=0, domain=nat_type, body=eq)
    graph = {"nodes": nodes, "root": root}
    _contract(MATHLIB_PROFILE, graph)
    return graph


class SignedRecurrenceResearch:
    """Durable elimination cursor, conjecture, and admission/replay checkpoint.

    Each coefficient elimination is atomic and can be retried with a
    larger allowance. No configured degree or lifetime-round ceiling.
    Checkpoint hashes detect accidental corruption, not hostile writers.
    """
    def __init__(self, memory, universe, summand):
        self.memory, self.db = memory, memory.db
        self.universe = _problem(universe, summand)
        self.summand = summand
        self.problem = _digest({"universe": self.universe, "summand": summand})
        self.project = _digest({"schema": "signed-recurrence/v1", "problem": self.problem})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS signed_recurrence(
            project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL)""")
        state = {"power": None, "residual": [], "coefficients": [], "rounds": 0,
                 "candidate": None, "proof": None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO signed_recurrence VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("signed recurrence requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM signed_recurrence WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing recurrence checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) !=
                {"power", "residual", "coefficients", "rounds", "candidate", "proof"}
                or type(state["rounds"]) is not int or state["rounds"] < 0
                or (state["power"] is not None and
                    (type(state["power"]) is not int or state["power"] < 0))
                or (state["proof"] is not None and type(state["proof"]) is not str)):
            raise ValueError("invalid recurrence checkpoint")
        _decode(state["residual"])
        _decode(state["coefficients"])
        return state, row[1]

    def _save(self, state, previous):
        checksum = _digest(state)
        self._idle()
        with self.db:
            changed = self.db.execute(
                "UPDATE signed_recurrence SET state=?,checksum=? WHERE project=? AND checksum=?",
                (json.dumps(state), checksum, self.project, previous)).rowcount
            if changed != 1:
                raise ValueError("recurrence checkpoint changed")
        return checksum

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "rounds": state["rounds"],
                "remaining_power": state["power"], "candidate": state["candidate"],
                "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap):
        state, previous = self._load()
        state["rounds"] += 1
        result = {"status": "deferred", "reason": "resource_limit"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                if state["power"] is None:
                    p = _polynomial(self.universe, self.summand)
                    state["power"] = max(p, default=0)+1
                    state["residual"] = _encode({k: Fraction(v) for k, v in p.items()})
                    previous = self._save(state, previous)
                while state["power"]:
                    power = state["power"]
                    charge_work(1)
                    residual, coefficients = _decode(state["residual"]), _decode(state["coefficients"])
                    value = residual.get(power-1, Fraction(0)) / power
                    if value:
                        charge_work(power)
                        coefficients[power] = value
                        for j in range(power):
                            residual[j] = residual.get(j, 0) - value * comb(power, j)
                    state["residual"], state["coefficients"] = _encode(residual), _encode(coefficients)
                    state["power"] -= 1
                    previous = self._save(state, previous)
                if state["candidate"] is None:
                    if state["residual"]:
                        raise ValueError("nonzero recurrence residual")
                    coefficients = _decode(state["coefficients"])
                    scale = 1
                    for value in coefficients.values():
                        charge_work(1)
                        scale = lcm(scale, value.denominator)
                    candidate = {"version": "signed-antidifference/v1", "problem": self.problem,
                                 "scale": scale, "coefficients":
                                 [[k, format(int(v*scale), "x")] for k,v in sorted(coefficients.items())]}
                    if not verify_candidate(self.universe, self.summand, candidate):
                        raise ValueError("signed recurrence certificate mismatch")
                    state["candidate"] = candidate
                    previous = self._save(state, previous)
                if check_cap == 0:
                    result = {"status": "conjecture"}
                else:
                    goal = signed_sum_graph(self.universe, self.summand, state["candidate"])
                    claim = _contract(MATHLIB_PROFILE, goal)
                    if state["proof"] is None:
                        state["proof"] = self.memory.admit(goal,
                            {"kind": "strategy", "strategy": "signed_sum_induction"},
                            profile=MATHLIB_PROFILE)
                        previous = self._save(state, previous)
                    item = self.memory.replay(state["proof"])
                    if (item["record"]["graph"] != goal
                            or item["record"]["profile"] != MATHLIB_PROFILE
                            or item["evidence"].get("status") != "kernel_checked"
                            or any(item["evidence"].get(k) != v for k,v in claim.items())):
                        raise ValueError("signed recurrence replay mismatch")
                    result = {"status": "kernel_checked", "goal": claim["id"], "proof": state["proof"]}
            except ResourceLimitError:
                pass
            except ReplayFailure as exc:
                result = {"status": "candidate_rejected" if exc.report.get("status") == "rejected"
                          else "deferred", "reason": "checker_" + exc.report.get("status", "unknown")}
                if "diagnostic" in exc.report:
                    result["diagnostic"] = exc.report["diagnostic"]
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            self._save(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "result": result, "usage": usage}
