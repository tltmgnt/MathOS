"""Resumable recursive discovery of closed logical lemmas.

Plans are search hints. Only TheoremMemory.admit/replay establishes a
checked formal result. The finite rule set is intentionally incomplete.
"""
import json

from mathos.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _append, _contract, _digest, _json,
)


def subgraph(graph, root):
    """Extract the reachable DAG without recursively walking Python frames."""
    nodes = graph["nodes"]
    seen, pending = set(), [root]
    while pending:
        i = pending.pop()
        if i in seen:
            continue
        seen.add(i)
        n = nodes[i]
        pending.extend(n[k] for k in ("left", "right", "arg", "fn", "domain", "body") if k in n)
        pending.extend(n.get("args", []))
    indices = {old: new for new, old in enumerate(sorted(seen))}
    result = []
    for i in sorted(seen):
        n = dict(nodes[i])
        for k in ("left", "right", "arg", "fn", "domain", "body"):
            if k in n:
                n[k] = indices[n[k]]
        if "args" in n:
            n["args"] = [indices[j] for j in n["args"]]
        result.append(n)
    return {"nodes": result, "root": indices[root]}


def _arrow(a, b):
    nodes = []
    x, y = _append(nodes, a), _append(nodes, b)
    nodes.append({"op": "arrow", "left": x, "right": y})
    return {"nodes": nodes, "root": len(nodes)-1}


def primitive(graph, profile):
    n = graph["nodes"][graph["root"]]
    if n == {"op": "const", "name": "True"}:
        return {"nodes": [{"op": "const", "name": "True.intro"}], "root": 0}
    if n["op"] not in ("eq", "arrow"):
        return None
    left, right = (subgraph(graph, n[k]) for k in ("left", "right"))
    if _contract(profile, left)["goal"] != _contract(profile, right)["goal"]:
        return None
    nodes = []
    if n["op"] == "eq":
        nodes.append({"op": "const", "name": "Eq.refl"})
        a = _append(nodes, left)
        nodes.append({"op": "app", "fn": 0, "args": [a]})
    else:
        a = _append(nodes, left)
        nodes.append({"op": "var", "binder": 0})
        nodes.append({"op": "lambda", "binder": 0, "domain": a, "body": len(nodes)-1})
    return {"nodes": nodes, "root": len(nodes)-1}


def alternative_arithmetic_terms(graph, profile, *, limits=None):
    """Bounded structural proposals from pinned Init arithmetic declarations.

    Match a closed numeral instance of Nat.add_zero or Nat.zero_add.
    Unlike definitional reflexivity, the candidate applies the named lemma.
    It reads no stored proof term and creates no record dependencies.
    Exact kernel admission remains the only authority.
    """
    if profile != INIT_PROFILE:
        return []
    from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError
    budget = Budget(Limits() if limits is None else limits)
    nodes = graph["nodes"]
    if len(nodes) > budget.limits.max_nodes:
        raise ResourceLimitError("alternative graph node limit exceeded")
    budget.tick(len(nodes))
    _contract(profile, graph)
    root = nodes[graph["root"]]
    if root["op"] != "eq":
        return []
    lhs, rhs = nodes[root["left"]], nodes[root["right"]]
    if (lhs["op"] != "app" or len(lhs["args"]) != 2 or
            nodes[lhs["fn"]] != {"op": "const", "name": "Nat.add"} or
            rhs["op"] != "nat"):
        return []
    a, b = (nodes[i] for i in lhs["args"])
    zero = {"op": "nat", "value": 0}
    names = []
    if b == zero and a == rhs:
        names.append("Nat.add_zero")
    if a == zero and b == rhs:
        names.append("Nat.zero_add")
    proposals = []
    for name in names:
        budget.tick(3)
        if budget.limits.max_nodes < 3:
            raise ResourceLimitError("alternative term node limit exceeded")
        proposals.append({"nodes": [{"op": "const", "name": name}, dict(rhs),
                                    {"op": "app", "fn": 0, "args": [1]}],
                          "root": 2})
    return proposals


def logical_routes(graph):
    n = graph["nodes"][graph["root"]]
    if n["op"] not in ("and", "or", "iff"):
        return
    a, b = (subgraph(graph, n[k]) for k in ("left", "right"))
    if n["op"] == "and":
        yield "and", [a, b]
    elif n["op"] == "or":
        yield "or_left", [a]
        yield "or_right", [b]
    else:
        yield "iff", [_arrow(a, b), _arrow(b, a)]


class ProofDiscovery:
    """Single-writer, durable agenda sharing the theorem-memory database.

    Each step performs one expansion or ready-route attempt. Reopening the
    database resumes the agenda. Kernel work is not checkpointed mid-call.
    Cyclic routes wait rather than creating circular proof certificates.
    """
    def __init__(self, memory, graph, *, profile=INIT_PROFILE):
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.root = _contract(profile, graph)["id"]
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS discovery_goal (
            project TEXT NOT NULL, id TEXT NOT NULL, graph TEXT NOT NULL,
            expanded INTEGER NOT NULL DEFAULT 0, proof TEXT,
            PRIMARY KEY(project, id)
        );
        CREATE INDEX IF NOT EXISTS discovery_pending
            ON discovery_goal(project, expanded, proof);
        CREATE TABLE IF NOT EXISTS discovery_route (
            project TEXT NOT NULL, id TEXT NOT NULL, goal TEXT NOT NULL,
            recipe TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
            PRIMARY KEY(project, id)
        );
        CREATE INDEX IF NOT EXISTS discovery_ready
            ON discovery_route(project, state, goal);
        """)
        self.project = _digest({"profile": profile, "root": self.root})
        with self.db:
            self._goal(graph)

    def _goal(self, graph):
        gid = _contract(self.profile, graph)["id"]
        self.db.execute("INSERT OR IGNORE INTO discovery_goal(project,id,graph) VALUES (?,?,?)",
                        (self.project, gid, _json(graph)))
        return gid

    def _read(self, gid):
        row = self.db.execute(
            "SELECT graph,proof FROM discovery_goal WHERE project=? AND id=?",
            (self.project, gid)).fetchone()
        if row is None:
            raise ValueError("missing discovery goal")
        graph = json.loads(row[0])
        if _contract(self.profile, graph)["id"] != gid:
            raise ValueError("corrupt discovery goal")
        return graph, row[1]

    def _route(self, gid, kind, children, function=None):
        args = [self._goal(g) for g in children]
        recipe = {"kind": kind, "goals": args, "function": function}
        rid = _digest({"goal": gid, "recipe": recipe})
        self.db.execute(
            "INSERT OR IGNORE INTO discovery_route(project,id,goal,recipe) VALUES (?,?,?,?)",
            (self.project, rid, gid, _json(recipe)))

    def _proof(self, gid, rid):
        item = self.memory.replay(rid)
        if item["evidence"]["id"] != gid or item["term"] is None:
            raise ValueError("discovery requires an exact exportable theorem")
        with self.db:
            self.db.execute("UPDATE discovery_goal SET proof=? WHERE project=? AND id=?",
                            (rid, self.project, gid))
        return {"status": "proved_goal", "goal": gid, "proof": rid}

    def _existing(self, graph):
        for rid in self.memory.exact_candidates(graph, profile=self.profile):
            try:
                item = self.memory.replay(rid)
            except (ValueError, ReplayFailure):
                continue
            if item["term"] is not None and item["evidence"]["id"] == _contract(self.profile, graph)["id"]:
                return rid
        return None

    def _expand(self, gid, graph, *, alternative_terms=False, limits=None):
        rid = self._existing(graph)
        if rid is not None:
            return self._proof(gid, rid)
        term = primitive(graph, self.profile)
        if term is not None:
            try:
                rid = self.memory.admit(graph, {"kind": "term", "term": term}, profile=self.profile)
                return self._proof(gid, rid)
            except ReplayFailure as exc:
                if exc.report.get("status") in ("deferred", "unavailable"):
                    return {"status": "deferred", "goal": gid}
            except ValueError:
                pass
        # Optional structured alternatives are independent of a withdrawn
        # primitive certificate. A failed candidate never establishes falsity.
        if alternative_terms:
            from mathos.proof_analysis.tga_engine import ResourceLimitError
            try:
                proposals = alternative_arithmetic_terms(graph, self.profile, limits=limits)
            except ResourceLimitError:
                return {"status": "deferred", "goal": gid,
                        "reason": "alternative term resource limit"}
            for candidate in proposals:
                try:
                    rid = self.memory.admit(graph, {"kind": "term", "term": candidate},
                                            profile=self.profile)
                    return self._proof(gid, rid)
                except ReplayFailure as exc:
                    if exc.report.get("status") in ("deferred", "unavailable"):
                        return {"status": "deferred", "goal": gid}
                except ValueError:
                    # In particular, do not readmit a quarantined recipe.
                    continue
        # Import lazily: schema matching uses this module's subgraph extractor.
        from mathos.memory.theorem_schema import specialize_matching
        matched = specialize_matching(self.memory, graph, profile=self.profile)
        if matched["status"] == "proved":
            return self._proof(gid, matched["proof"])
        if matched["status"] == "deferred":
            return {"status": "deferred", "goal": gid}
        target = _contract(self.profile, graph)["goal"]
        # Snapshot candidates before writing discovery tables; index hits are
        # hints only. Stored implications can introduce additional obligations.
        implications = []
        for rid, _ in self.memory.candidates(graph, profile=self.profile):
            try:
                record = self.memory._load(rid)
                f = record["graph"]
                top = f["nodes"][f["root"]]
                if top["op"] != "arrow" or record["profile"] != self.profile:
                    continue
                consequent = subgraph(f, top["right"])
                if _contract(self.profile, consequent)["goal"] == target:
                    implications.append((rid, subgraph(f, top["left"])))
            except ValueError:
                continue
        with self.db:
            for rule, children in logical_routes(graph):
                self._route(gid, rule, children)
            for rid, child in implications:
                self._route(gid, "apply", [child], rid)
            self.db.execute("UPDATE discovery_goal SET expanded=1 WHERE project=? AND id=?",
                            (self.project, gid))
        return {"status": "expanded", "goal": gid}

    def step(self):
        # A stored root pointer is never sufficient: replay even after restart.
        graph, rid = self._read(self.root)
        if rid is not None:
            try:
                item = self.memory.replay(rid)
                if item["evidence"]["id"] != self.root or item["term"] is None:
                    raise ValueError("root proof mismatch")
                return {"status": "proved", "goal": self.root, "proof": rid}
            except (ValueError, ReplayFailure):
                return {"status": "deferred", "goal": self.root, "reason": "root replay failed"}
        row = self.db.execute(
            "SELECT id FROM discovery_goal WHERE project=? AND expanded=0 AND proof IS NULL ORDER BY rowid LIMIT 1",
            (self.project,)).fetchone()
        if row:
            goal = row[0]
            return self._expand(goal, self._read(goal)[0])
        routes = self.db.execute("""
            SELECT r.id,r.goal,r.recipe FROM discovery_route r
            JOIN discovery_goal g ON r.project=g.project AND r.goal=g.id
            WHERE r.project=? AND r.state='pending' AND g.proof IS NULL ORDER BY r.rowid
            """, (self.project,))
        for route_id, gid, raw in routes:
            recipe = json.loads(raw)
            result = self._attempt_route(route_id, gid, recipe)
            if result is not None:
                return result
        return {"status": "unresolved", "goal": self.root}

    def _attempt_route(self, route_id, gid, recipe):
        """Shared proof execution boundary for legacy and Ω schedulers."""
        if _digest({"goal": gid, "recipe": recipe}) != route_id:
            raise ValueError("corrupt discovery route")
        args = [self._read(g)[1] for g in recipe["goals"]]
        if any(a is None for a in args):
            return None
        graph = self._read(gid)[0]
        try:
            if recipe["kind"] == "apply":
                rid = self.memory.compose(graph, recipe["function"], args, profile=self.profile)
            else:
                rid = self.memory.admit(graph, {"kind": "construct", "rule": recipe["kind"],
                                                 "arguments": args}, profile=self.profile)
            return self._proof(gid, rid)
        except ReplayFailure as exc:
            if exc.report.get("status") in ("deferred", "unavailable"):
                return {"status": "deferred", "goal": gid}
        except ValueError:
            pass
        with self.db:
            self.db.execute("UPDATE discovery_route SET state='rejected' WHERE project=? AND id=?",
                            (self.project, route_id))
        return {"status": "route_rejected", "goal": gid}

    def step_omega(self, *, limits=None, max_replays=1000, alternative_terms=False):
        """Opt-in grounded, fair scheduling; proof admission is unchanged."""
        from mathos.memory.omega_scheduling import step
        if type(alternative_terms) is not bool:
            raise ValueError("alternative_terms must be boolean")
        return step(self, limits=limits, max_replays=max_replays,
                    alternative_terms=alternative_terms)

    def gap_snapshot(self, *, limits=None, max_replays=1000):
        """Read-only diagnostics; modeled closure is not proof admission."""
        from mathos.memory.discovery_gaps import snapshot
        return snapshot(self, limits=limits, max_replays=max_replays)

    def refresh(self):
        """Retry with new knowledge or after quarantine; no proof is trusted."""
        with self.db:
            self.db.execute("UPDATE discovery_goal SET expanded=0,proof=NULL WHERE project=?",
                            (self.project,))
            self.db.execute("DELETE FROM discovery_route WHERE project=?", (self.project,))

    def run(self):
        """Yield durable steps until solved, deferred, or no route is ready."""
        while True:
            result = self.step()
            yield result
            if result["status"] in ("proved", "deferred", "unresolved"):
                return
