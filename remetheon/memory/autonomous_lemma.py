"""Autonomous lemma conjectures, independent proof jobs, and target reuse.

Conjectures come from conclusion decomposition and natural-literal
anti-unification of stored theorem graphs. Neither source metadata nor an
unproved conjecture is evidence. Only exact kernel-gated results are reused.
Trusted single writer; caller grants finite resources for each advance.
"""
import json

from remetheon.memory.indexed_discovery import IndexedProofResearch
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.scoped_discovery import ScopedProofResearch
from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _contract, _digest
from remetheon.memory.theorem_schema import generalize_pair, match_schema
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_NAT = {"nodes": [{"op": "const", "name": "Nat"}], "root": 0}


def conclusion_lemmas(graph, *, profile=INIT_PROFILE):
    """Propose conjunct obligations while retaining every enclosing premise.

    Do not split assumptions, existential witnesses, or disjunctive goals.
    The returned closed graphs are conjectures, not independent facts.
    """
    _contract(profile, graph)
    nodes = graph["nodes"]
    pending = [(graph["root"], ())]
    seen, emitted = set(), set()
    while pending:
        charge_work(1)
        root, wrappers = key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        node = nodes[root]
        op = node["op"]
        if op in ("forall", "arrow"):
            pending.append((node["body" if op == "forall" else "right"],
                            wrappers + (root,)))
        elif op == "and":
            for child in (node["left"], node["right"]):
                charge_work(len(nodes) + len(wrappers))
                arena = list(nodes)
                current = child
                for i in reversed(wrappers):
                    wrapper = dict(nodes[i])
                    wrapper["body" if wrapper["op"] == "forall" else "right"] = current
                    current = len(arena)
                    arena.append(wrapper)
                candidate = subgraph({"nodes": arena, "root": current}, current)
                gid = _contract(profile, candidate)["id"]
                if gid not in emitted:
                    emitted.add(gid)
                    yield candidate
                pending.append((child, wrappers))


def numeric_conjecture(a, b, *, profile=INIT_PROFILE):
    """Use anti-unification only when every disagreement is a Nat literal."""
    charge_work(len(a["nodes"]) + len(b["nodes"]))
    proposal = generalize_pair(a, b, _NAT, profile=profile)
    instances = proposal["instances"]
    if not instances[0] or any(
            arg["nodes"][arg["root"]]["op"] != "nat"
            for side in instances for arg in side):
        return None
    return proposal["graph"]


class AutonomousLemmaResearch:
    """Durable conjecture jobs and automatic feedback into target search.

    Each advance performs one generation, independent verification, or
    target action. Default scheduling rotates these three actions; callers
    may direct a grant to a particular phase. The numeric example horizon
    is frozen on creation; a new epoch includes later examples.
    """
    def __init__(self, memory, graph, *, profile=INIT_PROFILE, epoch=0,
                 abstraction="numeric"):
        if abstraction not in ("numeric", "symbolic"):
            raise ValueError("invalid abstraction policy")
        self.abstraction = abstraction
        if type(epoch) is not int or epoch < 0:
            raise ValueError("invalid lemma epoch")
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.graph = json.loads(json.dumps(graph))
        self.claim = _contract(profile, self.graph)
        identity = {"schema": "mathos.autonomous-lemma/v1",
                    "goal": self.claim["id"], "profile": profile, "epoch": epoch}
        if abstraction != "numeric":
            identity["abstraction"] = abstraction
        self.project = _digest(identity)
        self._idle()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS autonomous_lemma_project(
          project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS autonomous_lemma_job(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          goal TEXT NOT NULL, body TEXT NOT NULL, checksum TEXT NOT NULL,
          status TEXT NOT NULL, attempts INTEGER NOT NULL, proof TEXT,
          reused INTEGER NOT NULL DEFAULT 0,
          UNIQUE(project,goal));
        CREATE INDEX IF NOT EXISTS autonomous_lemma_pending
          ON autonomous_lemma_job(project,status,attempts,seq);
        CREATE INDEX IF NOT EXISTS autonomous_lemma_reuse
          ON autonomous_lemma_job(project,status,reused,seq);
        """)
        horizon = self.db.execute("SELECT COALESCE(MAX(rowid),0) FROM theorem_record").fetchone()[0]
        state = {"horizon": horizon, "outer": 0, "inner": 0, "decomposed": False,
                 "pairs_done": False, "rounds": 0,
                 "target_proof": None, "learned": 0}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO autonomous_lemma_project VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("lemma research requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM autonomous_lemma_project WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing lemma project")
        state = json.loads(row[0])
        integers = ("horizon", "outer", "inner", "rounds", "learned")
        if (_digest(state) != row[1] or set(state) !=
                set(integers) | {"decomposed", "pairs_done", "target_proof"}
                or any(type(state[k]) is not int or state[k] < 0 for k in integers)
                or any(type(state[k]) is not bool for k in ("decomposed", "pairs_done"))
                or (state["target_proof"] is not None
                    and type(state["target_proof"]) is not str)):
            raise ValueError("invalid lemma checkpoint")
        return state, row[1]

    def _write(self, state, previous):
        changed = self.db.execute(
            "UPDATE autonomous_lemma_project SET state=?,checksum=? WHERE project=? AND checksum=?",
            (json.dumps(state), _digest(state), self.project, previous)).rowcount
        if changed != 1:
            raise ValueError("lemma checkpoint changed")
        return _digest(state)

    def _enqueue(self, graph, origin):
        goal = _contract(self.profile, graph)["id"]
        if goal == self.claim["id"]:
            return 0
        body = {"graph": graph, "origin": origin}
        return self.db.execute(
            "INSERT OR IGNORE INTO autonomous_lemma_job"
            "(project,goal,body,checksum,status,attempts,proof) VALUES(?,?,?,?,?,0,NULL)",
            (self.project, goal, json.dumps(body), _digest(body), "pending")).rowcount

    def _generate(self, state):
        if not state["decomposed"]:
            candidates = [(g, {"kind": "conclusion"}) for g in
                          conclusion_lemmas(self.graph, profile=self.profile)]
            if self.abstraction == "symbolic":
                from remetheon.memory.symbolic_abstraction import operation_invariants
                candidates.extend(operation_invariants(self.graph, profile=self.profile))
            state["decomposed"] = True
            return candidates
        if state["pairs_done"]:
            return []
        # Finite horizon, monotone rowid pair cursor; no configured pair cap.
        row = self.db.execute(
            "SELECT a.rowid,a.id,b.rowid,b.id FROM theorem_record a "
            "JOIN theorem_record b ON b.rowid>a.rowid "
            "WHERE a.profile=? AND b.profile=? AND b.rowid<=? "
            "AND (a.rowid>? OR (a.rowid=? AND b.rowid>?)) "
            "ORDER BY a.rowid,b.rowid LIMIT 1",
            (self.profile, self.profile, state["horizon"], state["outer"],
             state["outer"], state["inner"])).fetchone()
        if row is None:
            state["pairs_done"] = True
            return []
        a, left, b, right = row
        try:
            x, y = self.memory._load(left), self.memory._load(right)
            if self.abstraction == "symbolic":
                from remetheon.memory.symbolic_abstraction import symbolic_conjecture
                candidate = symbolic_conjecture(x["graph"], y["graph"], profile=self.profile)
            else:
                candidate = numeric_conjecture(x["graph"], y["graph"], profile=self.profile)
        except ValueError:
            candidate = None
        state["outer"], state["inner"] = a, b
        return ([] if candidate is None else
                [(candidate, {"kind": self.abstraction + "_anti_unification",
                              "examples": [left, right]})])

    def _job(self):
        row = self.db.execute(
            "SELECT seq,goal,body,checksum,attempts FROM autonomous_lemma_job "
            "WHERE project=? AND status='pending' ORDER BY attempts,seq LIMIT 1",
            (self.project,)).fetchone()
        if row is None:
            return None
        seq, goal, raw, checksum, attempts = row
        body = json.loads(raw)
        if _digest(body) != checksum or _contract(self.profile, body["graph"])["id"] != goal:
            raise ValueError("changed lemma job")
        return seq, goal, body, attempts

    def _replay_target(self, rid):
        item = self.memory.replay(rid)
        if (item["record"]["graph"] != self.graph or item["record"]["profile"] != self.profile
                or item["evidence"].get("status") != "kernel_checked"
                or any(item["evidence"].get(k) != v for k, v in self.claim.items())):
            raise ValueError("target replay mismatch")
        return {"status": "kernel_checked", "proof": rid}

    def snapshot(self):
        state, _ = self._load()
        counts = dict(self.db.execute(
            "SELECT status,COUNT(*) FROM autonomous_lemma_job WHERE project=? GROUP BY status",
            (self.project,)))
        return {"project": self.project, "goal": self.claim["id"],
                "rounds": state["rounds"], "decomposed": state["decomposed"],
                "pairs_exhausted": state["pairs_done"], "pending": counts.get("pending", 0),
                "verified_history": counts.get("verified", 0),
                "unresolved": counts.get("unresolved", 0),
                "target_proof": state["target_proof"]}

    def advance(self, *, work_cap, check_cap, mode="auto"):
        if any(type(v) is not int or v < 0 for v in (work_cap, check_cap)):
            raise ValueError("invalid lemma allowance")
        if mode not in ("auto", "discover", "verify", "target"):
            raise ValueError("invalid lemma research mode")
        state, previous = self._load()
        phase = ("discover", "verify", "target")[state["rounds"] % 3] if mode == "auto" else mode
        state["rounds"] += 1
        result = {"status": "unresolved"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                charge_work(1)
                if phase == "discover":
                    proposed = dict(state)
                    candidates = self._generate(proposed)
                    with self.db:
                        added = sum(self._enqueue(g, origin) for g, origin in candidates)
                        previous = self._write(proposed, previous)
                    state = proposed
                    result = {"status": "conjectures_generated", "added": added}
                elif phase == "verify":
                    job = self._job()
                    if job is not None:
                        seq, goal, body, attempts = job
                        research = ScopedProofResearch(self.memory, body["graph"], profile=self.profile)
                        report = research.advance(work_cap=work_cap, check_cap=check_cap)["result"]
                        status = {"kernel_checked": "verified",
                                  "unresolved": "unresolved"}.get(report["status"], "pending")
                        proposed = dict(state)
                        proposed["learned"] += int(status == "verified")
                        with self.db:
                            self.db.execute(
                                "UPDATE autonomous_lemma_job SET status=?,attempts=?,proof=? "
                                "WHERE project=? AND seq=?",
                                (status, attempts + 1, report.get("proof"), self.project, seq))
                            previous = self._write(proposed, previous)
                        state = proposed
                        result = {**report, "lemma": goal}
                else:
                    if state["target_proof"] is not None:
                        result = self._replay_target(state["target_proof"])
                    else:
                        row = self.db.execute(
                            "SELECT seq,proof FROM autonomous_lemma_job WHERE project=? "
                            "AND status='verified' AND reused=0 ORDER BY seq LIMIT 1",
                            (self.project,)).fetchone()
                        if row is not None:
                            seq, source = row
                            try:
                                record = self.memory._load(source)
                                charge_work(len(record["graph"]["nodes"]) + len(self.graph["nodes"]))
                                args = match_schema(record["graph"], self.graph, profile=self.profile)
                                if args is not None:
                                    state["target_proof"] = self.memory.specialize(
                                        self.graph, source, args, profile=self.profile)
                            except ReplayFailure as exc:
                                if exc.report.get("status") != "rejected":
                                    raise
                            except ValueError:
                                pass
                            with self.db:
                                self.db.execute(
                                    "UPDATE autonomous_lemma_job SET reused=1 WHERE project=? AND seq=?",
                                    (self.project, seq))
                                previous = self._write(state, previous)
                            if state["target_proof"] is not None:
                                result = self._replay_target(state["target_proof"])
                        else:
                            # Fresh horizon includes every independently admitted lemma.
                            epoch = int(_digest({"project": self.project, "learned": state["learned"]}), 16)
                            research = IndexedProofResearch(self.memory, self.graph,
                                                            profile=self.profile, epoch=epoch)
                            result = research.advance(work_cap=work_cap, check_cap=check_cap)["result"]
                            if result["status"] == "kernel_checked":
                                state["target_proof"] = result["proof"]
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
        return {**self.snapshot(), "phase": phase, "result": result, "usage": usage}
