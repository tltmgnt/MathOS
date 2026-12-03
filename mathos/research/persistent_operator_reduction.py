"""Durable exact operator division, with independently checked final witnesses.

The formal abstract completeness lemmas are separate from this implementation.
No Python-to-Lean refinement or formal certificate of the algorithm is claimed.
"""
import json

from remetheon.memory.theorem_memory import MATHLIB_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError
from mathos.research.higher_difference import _add_scaled, _pack
from mathos.research.operator_algebra import _read, _decode, _encode, _key, _primitive, relation_graph
from mathos.research.operator_ideal import (
    _basis, _divides, _sub, _shift_scale, verify_ideal, verify_reduction,
)


class PersistentOperatorReduction:
    """Resume after each exact division step, including pending proof replay.

    Uses trusted single-writer theorem memory. An atomic certificate check
    or division step can need a larger grant. No lifetime step ceiling.
    """

    def __init__(self, memory, problem, certificate, operator):
        self.memory, self.db = memory, memory.db
        self.problem, self.certificate, self.operator = json.loads(
            json.dumps([problem, certificate, operator]))
        _read(self.problem)
        self.dimension = self.problem["variables"]
        _decode(self.operator, self.dimension)
        self.project = _digest({"schema": "persistent-operator-reduction/v1",
                                "problem": self.problem, "ideal": self.certificate,
                                "operator": self.operator})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS operator_reduction(
            project TEXT PRIMARY KEY,state TEXT NOT NULL,checksum TEXT NOT NULL)""")
        state = {"basis": None, "pending": self.operator, "quotients": None,
                 "remainder": [], "steps": 0, "rounds": 0,
                 "witness": None, "proof": None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO operator_reduction VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("reduction requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM operator_reduction WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing operator reduction checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) != {
                "basis", "pending", "quotients", "remainder", "steps", "rounds",
                "witness", "proof"} or any(type(state[k]) is not int or state[k] < 0
                                            for k in ("steps", "rounds"))):
            raise ValueError("invalid operator reduction checkpoint")
        return state, row[1]

    def _save(self, state, previous):
        self._idle()
        checksum = _digest(state)
        with self.db:
            changed = self.db.execute(
                "UPDATE operator_reduction SET state=?,checksum=? WHERE project=? AND checksum=?",
                (json.dumps(state), checksum, self.project, previous)).rowcount
            if changed != 1:
                raise ValueError("operator reduction checkpoint changed")
        return checksum

    def _step(self, state, basis):
        pending = _decode(state["pending"], self.dimension)
        remainder = _decode(state["remainder"], self.dimension)
        quotients = [_decode(q, self.dimension) for q in state["quotients"]]
        from mathos.research.operator_refinement import verify_transition
        before = (dict(pending), [dict(q) for q in quotients], dict(remainder))
        charge_work(1)
        lead = max(pending, key=_key)
        coefficient = pending[lead]
        for i, g in enumerate(basis):
            gl = max(g, key=_key)
            if _divides(gl, lead):
                shift = _sub(lead, gl)
                factor = coefficient/g[gl]
                _add_scaled(quotients[i], {shift: factor}, 1)
                _add_scaled(pending, _shift_scale(g, shift, factor), -1)
                break
        else:
            remainder[lead] = pending.pop(lead)
        from mathos.research.operator_trace import leading_rank
        source = _decode(self.operator, self.dimension)
        degree = max((sum(m) for m in source), default=0)
        if (not verify_transition(basis, before, (pending, quotients, remainder))
                or leading_rank(pending, self.dimension, degree) >=
                    leading_rank(before[0], self.dimension, degree)):
            raise ValueError("invalid ranked executable reduction transition")
        # No partial mutation of a persisted state on allowance denial.
        state.update(pending=_encode(pending), remainder=_encode(remainder),
                     quotients=[_encode(q) for q in quotients], steps=state["steps"]+1)

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "steps": state["steps"], "rounds": state["rounds"],
                "pending_terms": len(state["pending"]), "witness": state["witness"],
                "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap, max_steps=None):
        if max_steps is not None and (type(max_steps) is not int or max_steps < 0):
            raise ValueError("invalid per-round step limit")
        state, previous = self._load()
        state["rounds"] += 1
        start = state["steps"]
        result = {"status": "deferred", "reason": "resource_limit"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                if state["basis"] is None:
                    if not verify_ideal(self.problem, self.certificate):
                        raise ValueError("invalid ideal certificate")
                    basis = _basis(self.problem, self.certificate)
                    state["basis"] = [_encode(g) for g in basis]
                    state["quotients"] = [[] for _ in basis]
                    previous = self._save(state, previous)
                else:
                    basis = [_decode(g, self.dimension) for g in state["basis"]]
                while state["pending"] and (max_steps is None or state["steps"]-start < max_steps):
                    self._step(state, basis)
                    previous = self._save(state, previous)
                if state["pending"]:
                    result = {"status": "deferred", "reason": "round_step_limit"}
                else:
                    if state["witness"] is None:
                        witness = {"version": "operator-reduction/v1",
                                   "problem": _digest(self.problem),
                                   "ideal": _digest(self.certificate), "operator": self.operator,
                                   "quotients": state["quotients"], "remainder": state["remainder"],
                                   "member": not state["remainder"]}
                        if not verify_reduction(self.problem, self.certificate, witness):
                            raise ValueError("final reduction witness mismatch")
                        state["witness"] = witness
                        previous = self._save(state, previous)
                    witness = state["witness"]
                    # Revalidate final arithmetic even after restart; cached proof IDs
                    # and historical statuses are not current evidence.
                    if not verify_reduction(self.problem, self.certificate, witness):
                        raise ValueError("invalid stored witness")
                    source = _decode(self.operator, self.dimension)
                    if not witness["member"]:
                        result = {"status": "symbolic_nonmember"}
                    elif not source:
                        result = {"status": "zero_operator"}
                    elif check_cap == 0:
                        result = {"status": "symbolic_member"}
                    else:
                        normalized = {"version": "difference-operator/v1",
                                      "problem": _digest(self.problem),
                                      "operator": _pack(_primitive(source))}
                        goal = relation_graph(self.problem, normalized)
                        claim = _contract(MATHLIB_PROFILE, goal)
                        if state["proof"] is None:
                            state["proof"] = self.memory.admit(
                                goal, {"kind": "strategy", "strategy": "ring"},
                                profile=MATHLIB_PROFILE)
                            previous = self._save(state, previous)
                        item = self.memory.replay(state["proof"])
                        if (item["record"]["graph"] != goal
                                or item["record"]["profile"] != MATHLIB_PROFILE
                                or item["evidence"].get("status") != "kernel_checked"
                                or any(item["evidence"].get(k) != v for k,v in claim.items())):
                            raise ValueError("reduction proof replay mismatch")
                        result = {"status": "kernel_checked", "proof": state["proof"],
                                  "goal": claim["id"], "normalized_operator": normalized}
            except ResourceLimitError:
                pass
            except ReplayFailure as exc:
                result = {"status": "deferred", "reason": "checker_"+exc.report.get("status","unknown")}
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            self._save(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "result": result, "usage": usage}
