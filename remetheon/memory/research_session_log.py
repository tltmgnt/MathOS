"""Single-writer durable research accounting; checksums are not authentication.

A crash may leave durable theorem admissions without a receipt. Never infer
proof success from a pending reservation or resume an abandoned operation.
"""
import json

from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.governed_research import run_governed_session
from remetheon.memory.theorem_memory import _digest


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def validate_session_rows(contract, rows):
    """Pure bounded accounting validator shared by storage and export."""
    project_id = _digest(contract)
    if (contract.get("schema") != "mathos.research-session-log/v1"
            or type(contract.get("max_sessions")) is not int
            or not 1 <= contract["max_sessions"] <= 1024
            or any(type(contract.get(k)) is not int or contract[k] < 0
                   for k in ("check_cap", "work_cap"))):
        raise ValueError("invalid project allowance")
    if len(rows) > contract["max_sessions"]:
        raise ValueError("session count exceeded")
    prev, checks, work, pending, sessions = project_id, 0, 0, None, []
    for index, (seq, raw, checksum) in enumerate(rows, 1):
        body = json.loads(raw)
        if (seq != index or body["seq"] != seq or body["project"] != project_id
                or body["previous"] != prev or _digest(body) != checksum
                or pending is not None):
            raise ValueError("invalid session chain")
        request = body["request"]
        c, w = request["check_cap"], request["work_cap"]
        if any(type(x) is not int or x < 0 for x in (c, w)):
            raise ValueError("invalid reservation")
        if checks+c > contract["check_cap"] or work+w > contract["work_cap"]:
            raise ValueError("reservation exceeds project allowance")
        status = body["status"]
        receipt = body["receipt"]
        if status == "completed":
            if type(receipt) is not dict:
                raise ValueError("missing completed receipt")
            content = {k: v for k, v in receipt.items() if k != "receipt_id"}
            receipt_contract = receipt["contract"]
            if (receipt["schema"] != "mathos.governed-research-receipt/v1"
                    or _digest(content) != receipt["receipt_id"]
                    or any(receipt_contract.get(k) != contract[k]
                           for k in ("goal", "profile", "conditional_graph"))
                    or any(receipt_contract.get(k) != v for k, v in request.items())):
                raise ValueError("receipt contract mismatch")
            usage = receipt["usage"]
            if (usage["check_cap"] != c or usage["work_cap"] != w
                    or type(usage["checker_calls"]) is not int
                    or type(usage["charged_work_units"]) is not int
                    or not 0 <= usage["checker_calls"] <= c
                    or not 0 <= usage["charged_work_units"] <= w):
                raise ValueError("receipt usage mismatch")
            c, w = usage["checker_calls"], usage["charged_work_units"]
        elif status in ("pending", "abandoned"):
            if receipt is not None:
                raise ValueError("unexpected incomplete receipt")
            if status == "pending":
                pending = seq
        else:
            raise ValueError("unknown session status")
        checks += c
        work += w
        sessions.append({**body, "checksum": checksum})
        prev = checksum
    return {"project": project_id, "sessions": sessions, "pending": pending,
            "charged_checks": checks, "charged_work": work,
            "remaining_checks": contract["check_cap"]-checks,
            "remaining_work": contract["work_cap"]-work,
            "chain_head": prev, "historical_execution_authenticated": False}


class ResearchSessionLog:
    def __init__(self, context, *, name, check_cap, work_cap, max_sessions=128):
        if not isinstance(context, ContextualDiscovery):
            raise ValueError("expected contextual discovery")
        if type(name) is not str or not 1 <= len(name) <= 128:
            raise ValueError("invalid research name")
        if any(type(x) is not int or x < 0 for x in (check_cap, work_cap)):
            raise ValueError("invalid project allowance")
        if type(max_sessions) is not int or not 1 <= max_sessions <= 1024:
            raise ValueError("invalid session bound")
        self.context, self.db = context, context.memory.db
        self.contract = {"schema": "mathos.research-session-log/v1", "name": name,
                         "goal": context.goal_id, "profile": context.profile,
                         "conditional_graph": context.conditional_graph,
                         "check_cap": check_cap, "work_cap": work_cap,
                         "max_sessions": max_sessions}
        self.project = _digest(self.contract)
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS governed_research_project(
          id TEXT PRIMARY KEY, contract TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS governed_research_session(
          project TEXT NOT NULL REFERENCES governed_research_project(id),
          seq INTEGER NOT NULL, body TEXT NOT NULL, checksum TEXT NOT NULL,
          PRIMARY KEY(project,seq));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO governed_research_project VALUES (?,?)",
                            (self.project, _json(self.contract)))
        self.snapshot()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("session log requires idle single-writer memory")

    def _write(self, seq, body, previous=None):
        checksum = _digest(body)
        if previous is None:
            self.db.execute("INSERT INTO governed_research_session VALUES(?,?,?,?)",
                            (self.project, seq, _json(body), checksum))
        else:
            changed = self.db.execute(
                "UPDATE governed_research_session SET body=?,checksum=? "
                "WHERE project=? AND seq=? AND checksum=?",
                (_json(body), checksum, self.project, seq, previous)).rowcount
            if changed != 1:
                raise ValueError("session checkpoint changed")
        return checksum

    def snapshot(self):
        """Validate the bounded chain; account pending/abandoned at full cap."""
        self._idle()
        project = self.db.execute("SELECT contract FROM governed_research_project WHERE id=?",
                                  (self.project,)).fetchone()
        if project is None or json.loads(project[0]) != self.contract:
            raise ValueError("changed project contract")
        rows = self.db.execute(
            "SELECT seq,body,checksum FROM governed_research_session "
            "WHERE project=? ORDER BY seq LIMIT ?",
            (self.project, self.contract["max_sessions"]+1)).fetchall()
        return validate_session_rows(self.contract, rows)

    def advance(self, *, check_cap, work_cap, replay_checks, replay_work,
                rounds=1, allocation_policy="sequential", checker_weight=64,
                max_discovery_steps=8):
        """Persist reservation before invoking existing governed execution.

        A normal result closes the reservation and accounts reported usage.
        Unexpected exceptions leave the reservation pending and fully charged.
        No other writer or nested session may run concurrently.
        """
        request = dict(check_cap=check_cap, work_cap=work_cap, replay_checks=replay_checks,
                       replay_work=replay_work, rounds=rounds, allocation_policy=allocation_policy,
                       checker_weight=checker_weight, max_discovery_steps=max_discovery_steps)
        if (any(type(x) is not int or x < 0 for x in
                (check_cap, work_cap, replay_checks, replay_work, rounds))
                or replay_checks > check_cap or replay_work > work_cap
                or allocation_policy not in ("sequential", "adaptive", "cost_sensitive", "pareto")
                or any(type(x) is not int or x < 1 for x in (checker_weight, max_discovery_steps))):
            raise ValueError("invalid session request")
        state = self.snapshot()
        if state["pending"] is not None:
            raise ValueError("unresolved pending reservation")
        seq = len(state["sessions"])+1
        if (seq > self.contract["max_sessions"] or check_cap > state["remaining_checks"]
                or work_cap > state["remaining_work"]):
            raise ValueError("project allowance exhausted")
        body = {"project": self.project, "seq": seq, "previous": state["chain_head"],
                "request": request, "status": "pending", "receipt": None}
        with self.db:
            pending_hash = self._write(seq, body)
        receipt = run_governed_session(self.context, **request)
        self._idle()
        # Validate receipt before committing a refund of unused resources.
        usage = receipt["usage"]
        if (receipt["receipt_id"] != _digest({k: v for k, v in receipt.items() if k != "receipt_id"})
                or any(receipt["contract"].get(k) != v for k, v in request.items())
                or any(receipt["contract"].get(k) != self.contract[k]
                       for k in ("goal", "profile", "conditional_graph"))
                or usage["check_cap"] != check_cap or usage["work_cap"] != work_cap
                or type(usage["checker_calls"]) is not int
                or type(usage["charged_work_units"]) is not int
                or not 0 <= usage["checker_calls"] <= check_cap
                or not 0 <= usage["charged_work_units"] <= work_cap):
            raise ValueError("invalid execution receipt")
        with self.db:
            self._write(seq, {**body, "status": "completed", "receipt": receipt}, pending_hash)
        return self.snapshot()

    def abandon_pending(self):
        """Explicitly close interrupted reservation at full cost, never retry.

        Caller must establish that the previous writer has stopped.
        """
        state = self.snapshot()
        if state["pending"] is None:
            raise ValueError("no pending reservation")
        body = dict(state["sessions"][-1])
        checksum = body.pop("checksum")
        body["status"] = "abandoned"
        with self.db:
            self._write(body["seq"], body, checksum)
        return self.snapshot()
