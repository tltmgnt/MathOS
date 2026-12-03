"""Indexed, theorem-driven scoped proof exploration.

Theorem records are retrieval hints until freshly replayed. Each completed
proof uses only the referenced theorem witnesses and the exact target.
Finite rules and a frozen retrieval horizon, not a complete theorem prover.
Single trusted writer; atomic queue transitions, renewable allowances.
"""
import json

from remetheon.memory.scoped_discovery import _expand, _emit, _fresh, _REFS, _BIND
from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _append, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_EXPORTABLE = {"term", "apply", "specialize", "construct", "congruence",
               "transitivity", "scoped_apply"}


def _free(nodes, root):
    """Compute lexical free variables of a topologically ordered proof DAG."""
    free = []
    for n in nodes:
        charge_work(1)
        if n["op"] == "var":
            free.append({n["binder"]})
            continue
        names = set()
        for k in _REFS:
            if k in n:
                child = free[n[k]]
                charge_work(1 + len(child))
                if k == "body" and n["op"] in _BIND:
                    names.update(child - {n["binder"]})
                else:
                    names.update(child)
        for j in n.get("args", ()):
            charge_work(1 + len(free[j]))
            names.update(free[j])
        free.append(names)
    return free[root]


def _recipe(plan, profile):
    if len(plan["values"]) != 1:
        raise ValueError("invalid complete proof plan")
    nodes = list(plan["nodes"])
    root = plan["values"][0]
    free = _free(nodes, root)
    used = []
    for rid, binder, domain in reversed(plan["sources"]):
        charge_work(1)
        if binder in free:
            root = _emit(nodes, {"op": "lambda", "binder": binder,
                                 "domain": domain, "body": root})
            used.append(rid)
    term = {"nodes": nodes, "root": root}
    _contract(profile, term)
    return ({"kind": "scoped_apply", "term": term, "arguments": list(reversed(used))}
            if used else {"kind": "term", "term": term})


class IndexedProofResearch:
    """Row-indexed proof frontier plus automatic theorem retrieval.

    A project snapshots the theorem-record insertion high-water mark and
    scans same-profile records by indexed keyset. A new epoch permits an
    explicit new horizon. Alternate retrieval and FIFO proof expansion;
    when checker allowance is exhausted, continue unfinished plans only.
    No configured queue-length, lifetime-round or proof-depth ceiling.
    """
    def __init__(self, memory, graph, *, profile=INIT_PROFILE, epoch=0):
        if type(epoch) is not int or epoch < 0:
            raise ValueError("invalid retrieval epoch")
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.graph = json.loads(json.dumps(graph))
        self.claim = _contract(profile, self.graph)
        self.project = _digest({"schema": "mathos.indexed-proof-research/v1",
                                "goal": self.claim["id"], "profile": profile,
                                "epoch": epoch})
        self._idle()
        self.db.executescript("""
        CREATE INDEX IF NOT EXISTS theorem_profile_id ON theorem_record(profile,id);
        CREATE TABLE IF NOT EXISTS indexed_proof_project(
          project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS indexed_proof_plan(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          complete INTEGER NOT NULL, body TEXT NOT NULL, checksum TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS indexed_proof_fifo ON indexed_proof_plan(project,seq);
        CREATE INDEX IF NOT EXISTS indexed_proof_ready ON indexed_proof_plan(project,complete,seq);
        CREATE TABLE IF NOT EXISTS indexed_proof_source(
          project TEXT NOT NULL, rid TEXT NOT NULL, PRIMARY KEY(project,rid));
        """)
        if self.db.execute("SELECT 1 FROM indexed_proof_project WHERE project=?",
                           (self.project,)).fetchone() is None:
            horizon = self.db.execute("SELECT COALESCE(MAX(rowid),0) FROM theorem_record").fetchone()[0]
            state = {"horizon": horizon, "cursor": "", "retrieved": False,
                     "steps": 0, "rounds": 0, "proof": None}
            with self.db:
                self.db.execute("INSERT INTO indexed_proof_project VALUES(?,?,?)",
                                (self.project, json.dumps(state), _digest(state)))
                self._enqueue(self._seed([]))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("indexed research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM indexed_proof_project WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing indexed research state")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) != {
                "horizon", "cursor", "retrieved", "steps", "rounds", "proof"}
                or any(type(state[k]) is not int or state[k] < 0
                       for k in ("horizon", "steps", "rounds"))
                or type(state["cursor"]) is not str or type(state["retrieved"]) is not bool
                or (state["proof"] is not None and type(state["proof"]) is not str)):
            raise ValueError("invalid indexed project checkpoint")
        return state, row[1]

    def _write(self, state, previous):
        checksum = _digest(state)
        changed = self.db.execute(
            "UPDATE indexed_proof_project SET state=?,checksum=? WHERE project=? AND checksum=?",
            (json.dumps(state), checksum, self.project, previous)).rowcount
        if changed != 1:
            raise ValueError("indexed checkpoint changed")
        return checksum

    def _seed(self, sources):
        nodes = list(self.graph["nodes"])
        context, dependencies = [], []
        for rid in sources:
            charge_work(1)
            try:
                record = self.memory._load(rid)
            except ValueError:
                continue
            if record["profile"] != self.profile or record["recipe"]["kind"] not in _EXPORTABLE:
                continue
            charge_work(len(record["graph"]["nodes"]))
            domain = _append(nodes, record["graph"])
            binder = _fresh(nodes)
            witness = _emit(nodes, {"op": "var", "binder": binder})
            context.append([domain, witness])
            dependencies.append([rid, binder, domain])
        return {"nodes": nodes, "tasks": [["solve", self.graph["root"], context]],
                "values": [], "sources": dependencies}

    def _enqueue(self, plan):
        self.db.execute("INSERT INTO indexed_proof_plan(project,complete,body,checksum) VALUES(?,?,?,?)",
                        (self.project, int(not plan["tasks"]), json.dumps(plan), _digest(plan)))

    def _head(self, can_check):
        sql = ("SELECT seq,body,checksum FROM indexed_proof_plan WHERE project=? "
               + ("" if can_check else "AND complete=0 ") + "ORDER BY seq LIMIT 1")
        row = self.db.execute(sql, (self.project,)).fetchone()
        if row is None:
            return None
        seq, raw, checksum = row
        plan = json.loads(raw)
        if _digest(plan) != checksum:
            raise ValueError("changed proof frontier row")
        return seq, plan

    def _retrieve(self, state):
        row = self.db.execute(
            "SELECT id FROM theorem_record WHERE profile=? AND id>? AND rowid<=? "
            "ORDER BY id LIMIT 1",
            (self.profile, state["cursor"], state["horizon"])).fetchone()
        if row is None:
            state["retrieved"] = True
            return None, []
        rid = row[0]
        state["cursor"] = rid
        # Build alternatives outside the transaction so a denied work charge
        # never commits a cursor advance or a partially seeded plan.
        single = self._seed([rid])
        if not single["sources"]:
            return None, []
        sources = []
        for old, in self.db.execute(
                "SELECT rid FROM indexed_proof_source WHERE project=? ORDER BY rid",
                (self.project,)):
            charge_work(1)
            sources.append(old)
        plans = [single]
        if sources:
            combined = self._seed(sources + [rid])
            if len(combined["sources"]) > 1:
                plans.append(combined)
        return rid, plans

    def snapshot(self):
        state, _ = self._load()
        count = self.db.execute("SELECT COUNT(*) FROM indexed_proof_plan WHERE project=?",
                                (self.project,)).fetchone()[0]
        sources = self.db.execute("SELECT COUNT(*) FROM indexed_proof_source WHERE project=?",
                                  (self.project,)).fetchone()[0]
        return {"project": self.project, "goal": self.claim["id"], "steps": state["steps"],
                "rounds": state["rounds"], "frontier": count, "retrieved_sources": sources,
                "retrieval_exhausted": state["retrieved"], "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap):
        if any(type(v) is not int or v < 0 for v in (work_cap, check_cap)):
            raise ValueError("invalid indexed research allowance")
        state, previous = self._load()
        state["rounds"] += 1
        result = {"status": "unresolved"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                while True:
                    can_check = allowance.snapshot()["checker_calls"] < check_cap
                    if state["proof"] is not None:
                        charge_work(1)
                        item = self.memory.replay(state["proof"])
                        if (item["record"]["graph"] != self.graph or
                                item["record"]["profile"] != self.profile or
                                item["term"] is None or item["evidence"].get("status") != "kernel_checked"
                                or any(item["evidence"].get(k) != v for k, v in self.claim.items())):
                            raise ValueError("indexed proof replay mismatch")
                        result = {"status": "kernel_checked", "proof": state["proof"]}
                        break
                    head = self._head(can_check)
                    retrieve = not state["retrieved"] and (head is None or state["steps"] % 2 == 0)
                    if not retrieve and head is None:
                        if self._head(True) is not None:
                            result = {"status": "deferred", "reason": "no_checker_allowance"}
                        break
                    charge_work(1)
                    if retrieve:
                        proposed = dict(state)
                        rid, plans = self._retrieve(proposed)
                        proposed["steps"] += 1
                        with self.db:
                            if rid is not None:
                                self.db.execute("INSERT INTO indexed_proof_source VALUES(?,?)",
                                                (self.project, rid))
                            for p in plans:
                                self._enqueue(p)
                            previous = self._write(proposed, previous)
                        state = proposed
                    else:
                        seq, plan = head
                        proposed = dict(state)
                        successors = []
                        if plan["tasks"]:
                            successors = _expand(plan)
                        else:
                            recipe = _recipe(plan, self.profile)
                            try:
                                proposed["proof"] = self.memory.admit(
                                    self.graph, recipe, profile=self.profile)
                            except ReplayFailure as exc:
                                if exc.report.get("status") != "rejected":
                                    raise
                            except ValueError:
                                # Unusable or quarantined dependency is not evidence.
                                pass
                        proposed["steps"] += 1
                        with self.db:
                            self.db.execute("DELETE FROM indexed_proof_plan WHERE project=? AND seq=?",
                                            (self.project, seq))
                            for p in successors:
                                self._enqueue(p)
                            previous = self._write(proposed, previous)
                        state = proposed
            except ResourceLimitError:
                result = {"status": "deferred", "reason": "resource_limit"}
            except ReplayFailure as exc:
                result = {"status": "deferred", "reason": "checker_" +
                          exc.report.get("status", "unknown")}
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            with self.db:
                self._write(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "result": result, "usage": usage}
