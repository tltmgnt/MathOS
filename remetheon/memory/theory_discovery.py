"""Hierarchical structural generalization over verified theorem families.

All inferred abstractions are conjectures until independently kernel checked.
Hierarchy edges are witnessed by checked specializations, not similarity.
"""
import json

from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_schema import (
    alpha_equal, reflexive_schema_term, _children, _shape, _BIND, _REFS,
)
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _append, _contract, _digest, _json,
)


def _bound(binder, scope):
    for original, renamed in reversed(scope):
        if original == binder:
            return renamed
    return None


def generalize_scoped(a, b, domain, *, profile=INIT_PROFILE):
    """Preserve common binders and abstract only closed disagreements.

    A caller-supplied closed domain is proposed for all new parameters.
    Odd binder ids are fresh local binders, even ids are new parameters.
    Type compatibility and universal validity are left to Lean.
    """
    for g in (a, b, domain):
        _contract(profile, g)
    aa, bb = a["nodes"], b["nodes"]
    nodes, memo, holes, binders = [], {}, [], {}
    initial = (a["root"], b["root"], (), ())
    stack = [(initial, False)]
    while stack:
        state, done = stack.pop()
        if state in memo:
            continue
        i, j, ps, ts = state
        x, y = aa[i], bb[j]
        xc, yc = _children(x), _children(y)
        if x["op"] == y["op"] == "var":
            u, v = _bound(x["binder"], ps), _bound(y["binder"], ts)
            if u is None or u != v:
                raise ValueError("cannot generalize different local variable references")
            node = {"op": "var", "binder": u}
        elif _shape(x) != _shape(y) or len(xc) != len(yc):
            left, right = subgraph(a, i), subgraph(b, j)
            # Reject any disagreement that would capture an enclosing binder.
            _contract(profile, left)
            _contract(profile, right)
            for k, (l, r) in enumerate(holes):
                if alpha_equal(left, l, profile=profile) and alpha_equal(right, r, profile=profile):
                    break
            else:
                k = len(holes)
                holes.append((left, right))
            node = {"op": "var", "binder": 2*k}
        elif x["op"] in _BIND:
            fresh = binders.setdefault(state, 2*len(binders)+1)
            d = (x["domain"], y["domain"], ps, ts)
            h = (x["body"], y["body"], ps+((x["binder"], fresh),), ts+((y["binder"], fresh),))
            if not done:
                stack.extend([(state, True), (h, False), (d, False)])
                continue
            node = {"op": x["op"], "binder": fresh,
                    "domain": memo[d], "body": memo[h]}
        elif not done:
            stack.append((state, True))
            stack.extend(((u, v, ps, ts), False) for u, v in zip(xc, yc))
            continue
        else:
            node = dict(x)
            for key in _REFS:
                if key in x:
                    node[key] = memo[(x[key], y[key], ps, ts)]
            if "args" in x:
                node["args"] = [memo[(u, v, ps, ts)] for u, v in zip(x["args"], y["args"])]
        memo[state] = len(nodes)
        nodes.append(node)
    root = memo[initial]
    if holes:
        d = _append(nodes, domain)
        for k in reversed(range(len(holes))):
            nodes.append({"op": "forall", "binder": 2*k, "domain": d, "body": root})
            root = len(nodes)-1
    graph = {"nodes": nodes, "root": root}
    _contract(profile, graph)
    return {"status": "conjecture", "graph": graph,
            "instances": [[p[0] for p in holes], [p[1] for p in holes]]}


def pattern_term(graph):
    """Propose reusable equality or identity-implication lambda proofs.

    These are reviewed structural templates, not inferred inference rules.
    In both cases the exact goal must pass the kernel.
    """
    term = reflexive_schema_term(graph)
    if term is not None:
        return term
    root, telescope = graph["root"], []
    while graph["nodes"][root]["op"] == "forall":
        binder = graph["nodes"][root]
        telescope.append(binder)
        root = binder["body"]
    goal = graph["nodes"][root]
    if goal["op"] != "arrow":
        return None
    nodes = []
    _append(nodes, graph)
    fresh = max((n.get("binder", -1) for n in nodes), default=-1)+1
    nodes.append({"op":"var","binder":fresh})
    nodes.append({"op":"lambda","binder":fresh,"domain":goal["left"],"body":len(nodes)-1})
    for b in reversed(telescope):
        nodes.append({"op":"lambda","binder":b["binder"],"domain":b["domain"],
                      "body":len(nodes)-1})
    return {"nodes":nodes,"root":len(nodes)-1}


class TheoryDiscovery:
    """Persistent pair frontier and certified abstraction hierarchy.

    Profiles never mix. A new schema can itself become a frontier member.
    Source examples are research provenance, not premises of the new theorem.
    Each edge is backed by a separately checked specialization.
    """
    def __init__(self, memory, name, *, profile=INIT_PROFILE):
        if type(name) is not str or not name.strip():
            raise ValueError("theory requires a name")
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.project = _digest({"theory": name, "profile": profile, "version": 1})
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS theory_member (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            proof TEXT NOT NULL REFERENCES theorem_record(id),
            UNIQUE(project,proof)
        );
        CREATE TABLE IF NOT EXISTS theory_domain (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
            id TEXT NOT NULL, graph TEXT NOT NULL, UNIQUE(project,id)
        );
        CREATE TABLE IF NOT EXISTS theory_attempt (
            project TEXT NOT NULL, id TEXT NOT NULL, left_proof TEXT NOT NULL,
            right_proof TEXT NOT NULL, domain TEXT NOT NULL, status TEXT NOT NULL,
            result TEXT, PRIMARY KEY(project,id)
        );
        CREATE INDEX IF NOT EXISTS theory_attempt_status
            ON theory_attempt(project,status);
        CREATE TABLE IF NOT EXISTS theory_edge (
            project TEXT NOT NULL, schema_proof TEXT NOT NULL,
            example_proof TEXT NOT NULL, witness TEXT NOT NULL,
            PRIMARY KEY(project,schema_proof,example_proof,witness)
        );
        """)

    def _replay(self, rid):
        item = self.memory.replay(rid)
        if item["record"]["profile"] != self.profile:
            raise ValueError("cross-profile theory membership")
        return item

    def add(self, rid):
        self._replay(rid)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO theory_member(project,proof) VALUES (?,?)",
                            (self.project,rid))

    def add_domain(self, graph):
        claim = _contract(self.profile, graph)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO theory_domain(project,id,graph) VALUES (?,?,?)",
                            (self.project,claim["id"],_json(graph)))
        return claim["id"]

    def _next(self):
        # Stable insertion order gives old pairs precedence over new members.
        for left,right,did,raw in self.db.execute("""
            SELECT a.proof,b.proof,d.id,d.graph FROM theory_member a
            JOIN theory_member b ON a.project=b.project AND a.seq<b.seq
            JOIN theory_domain d ON a.project=d.project
            WHERE a.project=? ORDER BY b.seq,a.seq,d.seq
            """,(self.project,)):
            aid = _digest({"left": left,"right": right,"domain": did})
            if self.db.execute("SELECT 1 FROM theory_attempt WHERE project=? AND id=?",
                               (self.project,aid)).fetchone() is None:
                return aid,left,right,did,json.loads(raw)
        return None

    def _record(self, job, status, result=None, edges=()):
        aid,left,right,did,_ = job
        with self.db:
            self.db.execute("INSERT INTO theory_attempt VALUES (?,?,?,?,?,?,?)",
                            (self.project,aid,left,right,did,status,result))
            if result is not None:
                self.db.execute("INSERT OR IGNORE INTO theory_member(project,proof) VALUES (?,?)",
                                (self.project,result))
            self.db.executemany("INSERT OR IGNORE INTO theory_edge VALUES (?,?,?,?)",
                                ((self.project,result,example,witness) for example,witness in edges))
        return {"status":status,"left":left,"right":right,"schema":result}

    def step(self):
        job = self._next()
        if job is None:
            pending = self.db.execute(
                "SELECT 1 FROM theory_attempt WHERE project=? AND status='deferred' LIMIT 1",
                (self.project,)).fetchone()
            return {"status":"deferred" if pending else "unresolved"}
        _,left,right,did,domain = job
        try:
            if _contract(self.profile,domain)["id"] != did:
                raise ValueError("corrupt abstraction domain")
            a,b = (self._replay(r)["record"]["graph"] for r in (left,right))
            if alpha_equal(a,b,profile=self.profile):
                return self._record(job,"skipped")
            candidate = generalize_scoped(a,b,domain,profile=self.profile)
            args = candidate["instances"]
            if not args[0]:
                return self._record(job,"skipped")
            goal = candidate["graph"]
            # Only explicit, reusable proof terms can create hierarchy edges.
            term = pattern_term(goal)
            if term is None:
                return self._record(job,"unresolved_candidate")
            existing = None
            for rid in self.memory.schema_candidates(profile=self.profile):
                try:
                    item = self._replay(rid)
                    if item["term"] is not None and alpha_equal(
                            goal,item["record"]["graph"],profile=self.profile):
                        existing = rid
                        break
                except (ValueError,ReplayFailure):
                    continue
            schema = existing or self.memory.admit(
                goal,{"kind":"term","term":term},profile=self.profile)
            edges = []
            for example,target,terms in zip((left,right),(a,b),args):
                witness = self.memory.specialize(target,schema,terms,profile=self.profile)
                self._replay(witness)
                edges.append((example,witness))
            return self._record(job,"generalized",schema,edges)
        except ReplayFailure as exc:
            return self._record(job,"deferred" if exc.report.get("status") in (
                "deferred","unavailable") else "unresolved_candidate")
        except ValueError:
            return self._record(job,"unresolved_candidate")

    def edges(self):
        """Yield only freshly replayed exact specialization witnesses."""
        for schema,example,witness in self.db.execute("""
            SELECT schema_proof,example_proof,witness FROM theory_edge
            WHERE project=? ORDER BY schema_proof,example_proof,witness
            """,(self.project,)):
            try:
                self._replay(schema)
                a,w = self._replay(example),self._replay(witness)
                r = w["record"]["recipe"]
                if (r["kind"] == "specialize" and r["function"] == schema
                        and a["evidence"]["id"] == w["evidence"]["id"]):
                    yield {"schema":schema,"example":example,"witness":witness}
            except (ValueError,ReplayFailure):
                continue

    def retry_deferred(self):
        with self.db:
            self.db.execute("DELETE FROM theory_attempt WHERE project=? AND status='deferred'",
                            (self.project,))

    def run(self, *, work_budget=None):
        if work_budget is not None and (type(work_budget) is not int or work_budget<0):
            raise ValueError("invalid work budget")
        count = 0
        while work_budget is None or count<work_budget:
            event = self.step()
            yield event
            if event["status"] in ("unresolved","deferred") and "left" not in event:
                return
            count += 1
        yield {"status":"deferred","reason":"work budget"}
