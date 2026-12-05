"""Replay-gated research integration: scoped refinement, bridges and gap tasks.

Track labels and dependency completion are scheduling metadata, not implications
of a Millennium claim. Only the existing trusted kernel admits proof recipes.
"""
import json
from math import lcm

from remetheon.memory.adaptive_research import AdaptiveResearch
from remetheon.memory.portable_theorems import export_records, import_records
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, MATHLIB_PROFILE, ReplayFailure, _contract, _digest, _json,
)
from mathos.research.analytic_intervals import unpack
from mathos.research.weak_compactness import compactness
from mathos.research.topological_gaps import TRACKS


def exact_replay(memory, rid, graph, profile):
    item = memory.replay(rid)
    claim = _contract(profile, graph)
    evidence = item["evidence"]
    if evidence.get("status") != "kernel_checked" or any(
            evidence.get(k) != v for k, v in claim.items()):
        raise ValueError("proof does not establish the exact requested goal")
    return item


def compactness_goal(energy, order, epsilon, certificate):
    """Translate the exact net-radius inequality into closed Nat arithmetic.

    Recompute the complete Python certificate first. Clearing positive
    denominators is a reviewed translation, not a formal refinement of the
    infinite Hilbert-space theorem or of the Python runtime.
    """
    if certificate != compactness(energy, order, epsilon):
        raise ValueError("invalid weighted compactness certificate")
    tail = unpack(certificate["tail_squared_bound"])
    rounding = unpack(certificate["rounding_squared_bound"])
    eps = unpack(certificate["epsilon"])
    denominator = lcm(tail.denominator, rounding.denominator, (eps*eps).denominator)
    a, b, c = (int(x*denominator) for x in (tail, rounding, eps*eps))
    nodes = [
        {"op": "const", "name": "Nat.add"},
        {"op": "const", "name": "LE.le"},
        {"op": "const", "name": "Nat.succ"},
        {"op": "nat", "value": a},
        {"op": "nat", "value": b},
        {"op": "nat", "value": c},
        {"op": "app", "fn": 0, "args": [3, 4]},
        {"op": "app", "fn": 2, "args": [6]},
        {"op": "app", "fn": 1, "args": [7, 5]},
    ]
    return {"nodes": nodes, "root": 8}


def refine_compactness(memory, energy, order, epsilon, certificate):
    graph = compactness_goal(energy, order, epsilon, certificate)
    rid = memory.admit(graph, {"kind": "strategy", "strategy": "decide"})
    exact_replay(memory, rid, graph, INIT_PROFILE)
    return {"scope": "cleared-denominator net-radius inequality only",
            "goal": graph, "proof": rid}


def replay_compactness(memory, energy, order, epsilon, certificate, packet):
    graph = compactness_goal(energy, order, epsilon, certificate)
    if (set(packet) != {"scope", "goal", "proof"} or
            packet["scope"] != "cleared-denominator net-radius inequality only" or
            packet["goal"] != graph):
        raise ValueError("refinement packet mismatch")
    return exact_replay(memory, packet["proof"], graph, INIT_PROFILE)


def synthesize_bridges(memory, facts, rules, *, profile=INIT_PROFILE, budget):
    """Forward-chain reviewed explicit implications across supplied domains.

    Facts/rules are theorem IDs, not raw claims. A matching premise is a
    proposal only; checked composition retains both theorem dependencies.
    The caller supplies the rule vocabulary and work budget.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative work budget required")
    known = {}
    for rid in facts:
        item = memory.replay(rid)
        body = item["record"]
        if body["profile"] != profile:
            raise ValueError("cross-profile proof reuse is unsupported")
        if item["term"] is not None:
            known[_contract(profile, body["graph"])["goal"]] = rid
    reviewed = []
    for rid in rules:
        item = memory.replay(rid)
        body = item["record"]
        g = body["graph"]
        node = g["nodes"][g["root"]]
        if body["profile"] != profile or node["op"] != "arrow" or item["term"] is None:
            raise ValueError("explicit same-profile implication required")
        left = {"nodes": g["nodes"], "root": node["left"]}
        right = {"nodes": g["nodes"], "root": node["right"]}
        reviewed.append((rid, _contract(profile, left)["goal"], right))
    attempted = set()
    while budget:
        progress = False
        for rid, left, right in reviewed:
            target = _contract(profile, right)["goal"]
            if left not in known or target in known or (rid, known[left]) in attempted:
                continue
            fact = known[left]
            attempted.add((rid, fact))
            budget -= 1
            try:
                proof = memory.compose(right, rid, [fact], profile=profile)
                exact_replay(memory, proof, right, profile)
            except (ReplayFailure, ValueError):
                yield {"status": "unresolved", "rule": rid, "premise": fact}
            else:
                known[target] = proof
                progress = True
                yield {"status": "kernel_checked", "rule": rid, "premise": fact,
                       "goal": right, "proof": proof}
            if not budget:
                return
        if not progress:
            return


def discover_stored_bridges(memory, facts, *, profile=INIT_PROFILE, scan_budget, budget):
    """Find reusable explicit implications without a caller-supplied rule list.

    Index lookup is only a hint. Quarantined or failed records are skipped;
    each proposed application is freshly replayed by synthesize_bridges.
    """
    if type(scan_budget) is not int or scan_budget < 0:
        raise ValueError("nonnegative scan budget required")
    if type(budget) is not int or budget < 0:
        raise ValueError("nonnegative work budget required")
    if profile not in (INIT_PROFILE, MATHLIB_PROFILE):
        raise ValueError("unknown theorem profile")
    rules = []
    rows = list(memory.db.execute(
        "SELECT id FROM theorem_feature WHERE profile=? AND feature='root:arrow' ORDER BY id LIMIT ?",
        (profile, scan_budget)))
    for (rid,) in rows:
        try:
            item = memory.replay(rid)
        except (ReplayFailure, ValueError):
            continue
        if item["term"] is not None:
            rules.append(rid)
    yield from synthesize_bridges(memory, facts, rules, profile=profile, budget=budget)


class GapAgenda:
    """Single-central-writer durable, typed sub-obligation queue.

    Independent machines may compute and exchange portable JSON proof
    recipes. No shared SQLite file, remote status flag, or transport is trusted.
    Scheduling dependencies are rechecked and do not imply logical entailment.
    """
    def __init__(self, memory):
        self.memory, self.db = memory, memory.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS acceleration_gap (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
            body TEXT NOT NULL, proof TEXT, attempts INTEGER NOT NULL DEFAULT 0
        )""")
        self.db.commit()

    def _load(self, job):
        row = self.db.execute("SELECT body,proof FROM acceleration_gap WHERE id=?",
                              (job,)).fetchone()
        if row is None:
            raise ValueError("unknown gap task")
        body = json.loads(row[0])
        if _digest(body) != job:
            raise ValueError("gap task identity mismatch")
        return body, row[1]

    def submit(self, track, gap, graph, *, profile=INIT_PROFILE, dependencies=()):
        if track not in TRACKS or gap not in TRACKS[track]:
            raise ValueError("unknown track or infrastructure gap")
        _contract(profile, graph)
        deps = sorted(set(dependencies))
        for dep in deps:
            self._load(dep)
        body = {"version": "typed-gap/v1", "track": track, "gap": gap,
                "profile": profile, "graph": graph, "dependencies": deps}
        job = _digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO acceleration_gap(id,body) VALUES (?,?)",
                            (job, _json(body)))
        self._load(job)
        return job

    def _check_dependencies(self, body):
        pending = list(body["dependencies"])
        seen = set()
        while pending:
            job = pending.pop()
            if job in seen:
                continue
            seen.add(job)
            dep, proof = self._load(job)
            if proof is None:
                raise ValueError("prerequisite not checked")
            exact_replay(self.memory, proof, dep["graph"], dep["profile"])
            pending.extend(dep["dependencies"])

    def status(self, job):
        body, proof = self._load(job)
        try:
            self._check_dependencies(body)
        except (ReplayFailure, ValueError):
            return "blocked"
        if proof is None:
            return "open"
        try:
            exact_replay(self.memory, proof, body["graph"], body["profile"])
        except (ReplayFailure, ValueError):
            return "stale"
        return "subgoal_checked"

    def request(self, job):
        body, _ = self._load(job)
        self._check_dependencies(body)
        return {"job": job, "body": body}

    def accept(self, job, packet):
        body, _ = self._load(job)
        self._check_dependencies(body)
        if (type(packet) is not dict or set(packet) != {"job", "root", "records", "digest"}
                or packet["job"] != job or _digest({k: packet[k] for k in
                    ("job", "root", "records")}) != packet["digest"]):
            raise ValueError("worker packet mismatch")
        import_records(self.memory, packet["records"], packet["root"],
                       body["graph"], body["profile"])
        exact_replay(self.memory, packet["root"], body["graph"], body["profile"])
        with self.db:
            self.db.execute("UPDATE acceleration_gap SET proof=? WHERE id=?",
                            (packet["root"], job))
        return "subgoal_checked"

    def step(self, *, actions):
        if type(actions) is not int or actions < 1:
            raise ValueError("positive action budget required")
        rows = list(self.db.execute(
            "SELECT id FROM acceleration_gap ORDER BY attempts,seq"))
        for (job,) in rows:
            state = self.status(job)
            if state not in ("open", "stale"):
                continue
            body, _ = self._load(job)
            with self.db:
                self.db.execute("UPDATE acceleration_gap SET attempts=attempts+1 WHERE id=?",
                                (job,))
            session = AdaptiveResearch(self.memory, body["graph"], profile=body["profile"])
            # A stale or exhausted session may be retried with new memory.
            last = None
            for event in session.run(work_budget=actions):
                last = event
                if event["status"] == "proved":
                    return {"job": job, "status": self.accept(
                        job, worker_packet(self.memory, self.request(job), event["proof"]))}
            if last and last.get("status") in ("unresolved", "deferred") and last.get("reason") != "work budget":
                session.retry()
            return {"job": job, "status": "open", "last": last}
        return {"status": "idle_or_blocked"}


def worker_packet(memory, request, root):
    if (set(request) != {"job", "body"} or _digest(request["body"]) != request["job"]):
        raise ValueError("invalid request identity")
    body = request["body"]
    exact_replay(memory, root, body["graph"], body["profile"])
    packet = {"job": request["job"], "root": root,
              "records": list(export_records(memory, root))}
    return {**packet, "digest": _digest(packet)}


def solve_request(memory, request, *, actions):
    if type(actions) is not int or actions < 1:
        raise ValueError("positive action budget required")
    if set(request) != {"job", "body"} or _digest(request["body"]) != request["job"]:
        raise ValueError("invalid request identity")
    body = request["body"]
    session = AdaptiveResearch(memory, body["graph"], profile=body["profile"])
    for event in session.run(work_budget=actions):
        if event["status"] == "proved":
            return worker_packet(memory, request, event["proof"])
    return None
