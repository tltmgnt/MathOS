"""Content-addressed predicate discovery and checked semantic transport.

Names are repository-local aliases for closed UMIR lambdas, not new axioms
or global Lean declarations. All uses expand the definition into the goal.
"""
import json
from remetheon.memory import autonomous_kernel_theory as t
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm
from remetheon.memory.proof_discovery import subgraph

PROFILE = tm.MATHLIB_PROFILE
STRATEGIES = ("simplify", "propositional", "linear", "nonlinear")


def _signature(graph):
    prefix, root = t.telescope(graph)
    if not prefix or len({b["binder"] for b in prefix}) != len(prefix):
        raise ValueError("distinct nonempty telescope required")
    # First grammar: independent closed domains, not dependent telescopes.
    domains = [subgraph(graph, b["domain"]) for b in prefix]
    for domain in domains:
        ml.contract(domain)
    return domains, root


def _wrap(nodes, root, prefix):
    for b in reversed(prefix):
        nodes.append({**b, "body": root})
        root = len(nodes) - 1
    result = subgraph({"nodes": nodes, "root": root}, root)
    ml.contract(result)
    return result


def fragments(graph):
    """Discover proposition-valued guards/conclusions/connectives in a theorem."""
    _, root = _signature(graph)
    prefix, _ = t.telescope(graph)
    seen, pending = set(), [root]
    while pending:
        i = pending.pop()
        if i in seen:
            continue
        seen.add(i)
        node = graph["nodes"][i]
        yield _wrap(list(graph["nodes"]), i, prefix)
        if node["op"] in ("arrow", "and", "or", "iff"):
            pending.extend([node["right"], node["left"]])
        elif node["op"] == "not":
            pending.append(node["arg"])


def _maps(source, target):
    """Generate one reviewed, directed map per argument, or reject the pair."""
    left, _ = _signature(source)
    right, _ = _signature(target)
    if len(left) != len(right):
        raise ValueError("different arity")
    result = []
    for a, b in zip(left, right):
        if t.fingerprint(a) == t.fingerprint(b):
            result.append(None)
            continue
        src, dst = a["nodes"][a["root"]], b["nodes"][b["root"]]
        if dst != {"op": "const", "name": "Nat"} or src not in (
                {"op": "const", "name": "Int"}, {"op": "const", "name": "Real"}):
            raise ValueError("no reviewed map")
        nodes = []
        domain = tm._append(nodes, b)
        codomain = tm._append(nodes, a)
        x = len(nodes)
        nodes.append({"op": "var", "binder": 0})
        cast = len(nodes)
        nodes.append({"op": "const", "name": "Nat.cast"})
        nodes.append({"op": "app", "fn": cast, "args": [x]})
        nodes.append({"op": "ascribe", "left": len(nodes)-1, "right": codomain})
        nodes.append({"op": "lambda", "binder": 0, "domain": domain, "body": len(nodes)-1})
        result.append({"nodes": nodes, "root": len(nodes)-1})
    return result


def _application(nodes, source, target):
    maps = _maps(source, target)
    prefix, _ = t.telescope(target)
    fn = tm._append(nodes, t.predicate(source))
    args = []
    for b, mapping in zip(prefix, maps):
        arg = len(nodes)
        nodes.append({"op": "var", "binder": b["binder"]})
        if mapping is not None:
            mf = tm._append(nodes, mapping)
            nodes.append({"op": "app", "fn": mf, "args": [arg]})
            arg = len(nodes)-1
        args.append(arg)
    nodes.append({"op": "app", "fn": fn, "args": args})
    return len(nodes)-1


def bridge(source, target):
    """Exact pointwise iff between a pulled-back source and target body."""
    prefix, root = t.telescope(target)
    nodes = list(target["nodes"])
    applied = _application(nodes, source, target)
    nodes.append({"op": "iff", "left": applied, "right": root})
    return _wrap(nodes, len(nodes)-1, prefix)


def variants(schema):
    """Propose reviewed semantic variants, never assume their equivalence."""
    domains, root = _signature(schema)
    prefix, _ = t.telescope(schema)
    node = schema["nodes"][root]
    nodes = list(schema["nodes"])
    if node["op"] in ("eq","and","or","iff"):
        nodes.append({**node, "left":node["right"], "right":node["left"]})
        yield _wrap(nodes, len(nodes)-1, prefix)
    elif node["op"] == "arrow":
        guard = nodes[node["left"]]
        if guard["op"] == "and":
            nodes.append({**guard, "left":guard["right"], "right":guard["left"]})
            nodes.append({**node, "left":len(nodes)-1})
            yield _wrap(nodes, len(nodes)-1, prefix)

    # Restrict all reviewed Int/Real parameters along Nat casts. Preserve
    # other closed domains. The target is an explicit pullback, not a claim
    # that an arbitrary theorem survives replacing its carrier or operations.
    if any(d["nodes"][d["root"]] in ({"op":"const","name":"Int"},{"op":"const","name":"Real"})
           for d in domains):
        nodes, binders = [], []
        for b,d in zip(prefix,domains):
            if d["nodes"][d["root"]] in ({"op":"const","name":"Int"},{"op":"const","name":"Real"}):
                d = t.domain("Nat")
            binders.append({**b, "domain":tm._append(nodes,d)})
        nodes.append({"op":"const","name":"True"})
        dummy = _wrap(nodes, len(nodes)-1, binders)
        nodes = list(dummy["nodes"])
        applied = _application(nodes, schema, dummy)
        yield _wrap(nodes, applied, t.telescope(dummy)[0])


def transport_proof(target, source, equivalence, source_name, bridge_name):
    """Replayable fixed proof template; source and bridge are dependencies."""
    from remetheon.memory.universal_ir import render
    if t.fingerprint(bridge(source, target)) != t.fingerprint(equivalence):
        raise ValueError("semantic bridge targets a different transport")
    maps = _maps(source, target)
    args = ["semantic_arg_" + str(i) for i in range(len(maps))]
    mapped = [arg if m is None else "(" + render(m, allowed_constants=ml.MATHLIB_CONSTANTS)
              + " " + arg + ")" for arg, m in zip(args, maps)]
    return ("intro " + " ".join(args) + "; exact (" + bridge_name + " "
            + " ".join(args) + ").mp (" + source_name + " " + " ".join(mapped) + ")")


class SemanticLab:
    """Durable definition catalog and directed semantic pair frontier.

    Single coordinator; uses the structural laboratory's project and database.
    Each step is finite assuming individual kernel calls return.
    """
    def __init__(self, path, memory, name="default"):
        self.lab = t.TheoryLab(path, memory, name)
        self.memory, self.db, self.project = memory, self.lab.db, self.lab.project
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS semantic_definition(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          id TEXT NOT NULL, schema TEXT NOT NULL, witness TEXT NOT NULL,
          UNIQUE(project,id));
        CREATE TABLE IF NOT EXISTS semantic_source(
          project TEXT NOT NULL, id TEXT NOT NULL, proof TEXT NOT NULL,
          PRIMARY KEY(project,id,proof));
        CREATE TABLE IF NOT EXISTS semantic_scan(
          project TEXT NOT NULL, proof TEXT NOT NULL, PRIMARY KEY(project,proof));
        CREATE TABLE IF NOT EXISTS semantic_pair(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          src TEXT NOT NULL, dst TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0,
          turns INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'pending',
          proof TEXT, UNIQUE(project,src,dst));
        CREATE TABLE IF NOT EXISTS semantic_transfer(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
          source TEXT NOT NULL, dst TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          turns INTEGER NOT NULL DEFAULT 0, proof TEXT, UNIQUE(project,source,dst));
        CREATE TABLE IF NOT EXISTS semantic_clock(
          project TEXT PRIMARY KEY, phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO semantic_clock VALUES (?,0)", (self.project,))

    def close(self):
        self.lab.close()

    def _store(self, schema):
        sig = t.fingerprint(schema)
        existing = self.db.execute("SELECT 1 FROM semantic_definition WHERE project=? AND id=?",
                                   (self.project, sig)).fetchone()
        if existing:
            self.definition(sig)
            return sig
        goal = bridge(schema, schema)
        witness = self.memory.admit(goal, {"kind":"strategy", "strategy":"intro_reflexivity"},
                                    profile=PROFILE)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO semantic_definition(project,id,schema,witness) VALUES (?,?,?,?)",
                            (self.project, sig, tm._json(schema), witness))
        return sig

    def propose(self, schema):
        """Register a well-typed predicate candidate, not a theorem."""
        return self._store(schema)

    def definition(self, sig):
        row = self.db.execute("SELECT schema,witness FROM semantic_definition WHERE project=? AND id=?",
                              (self.project, tm._id(sig))).fetchone()
        if row is None:
            raise ValueError("unknown definition")
        graph = json.loads(row[0])
        if t.fingerprint(graph) != sig:
            raise ValueError("corrupt definition")
        item = self.memory.replay(row[1])
        if item["record"]["profile"] != PROFILE or item["evidence"]["id"] != ml.contract(bridge(graph,graph))["id"]:
            raise ValueError("definition witness mismatch")
        return {"name":"predicate_"+sig, "schema":graph, "body":t.predicate(graph), "witness":row[1]}

    def add(self, proof):
        self.lab.add(proof)
        graph = self.memory.replay(proof)["record"]["graph"]
        try:
            candidates = fragments(graph)
            full = t.fingerprint(graph)
            for schema in candidates:
                sig = self._store(schema)
                for candidate in variants(schema):
                    self._store(candidate)
                if sig == full:
                    with self.db:
                        self.db.execute("INSERT OR IGNORE INTO semantic_source VALUES (?,?,?)",
                                        (self.project,sig,proof))
        except ValueError:
            # Unsupported scope or a corrupt/quarantined witness is not a proof.
            # Do not mark an invalid catalog witness as usable.
            raise
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO semantic_scan VALUES (?,?)", (self.project,proof))

    def _scan(self):
        row = self.db.execute("""SELECT m.proof FROM kernel_theory_member m
          WHERE m.project=? AND NOT EXISTS(SELECT 1 FROM semantic_scan s
          WHERE s.project=m.project AND s.proof=m.proof) ORDER BY m.seq LIMIT 1""",
                              (self.project,)).fetchone()
        if row is None:
            return None
        proof = row[0]
        try:
            self.add(proof)
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            if status not in ("deferred","unavailable"):
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO semantic_scan VALUES (?,?)",(self.project,proof))
            return {"status":status,"source":proof}
        except ValueError:
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO semantic_scan VALUES (?,?)",(self.project,proof))
            return {"status":"unsupported_source","source":proof}
        return {"status":"definitions_discovered","source":proof}

    def _expand(self):
        row = self.db.execute("""SELECT a.id,b.id FROM semantic_definition a
          JOIN semantic_definition b ON a.project=b.project AND a.id<>b.id
          WHERE a.project=? AND NOT EXISTS(SELECT 1 FROM semantic_pair p
          WHERE p.project=a.project AND p.src=a.id AND p.dst=b.id)
          ORDER BY max(a.seq,b.seq),a.seq,b.seq LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return None
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO semantic_pair(project,src,dst) VALUES (?,?,?)",
                            (self.project,*row))
        return {"status":"semantic_pair_proposed","source":row[0],"target":row[1]}

    def _work(self):
        row = self.db.execute("""SELECT seq,src,dst,attempt FROM semantic_pair
          WHERE project=? AND status='pending' ORDER BY turns,seq LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return None
        seq,src,dst,attempt = row
        proof = None
        state = "pending"
        try:
            left,right = self.definition(src)["schema"],self.definition(dst)["schema"]
            goal = bridge(left,right)
            proof = c.admit(self.memory,goal,{"kind":"kernel_compose","rule":"derive",
                                            "strategy":STRATEGIES[attempt],"premises":[]})
            state = "proved"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            if status not in ("deferred","unavailable"):
                attempt += 1
                if attempt == len(STRATEGIES):
                    state = "unresolved"
        except ValueError:
            state = "unsupported"
        with self.db:
            self.db.execute("UPDATE semantic_pair SET attempt=?,turns=turns+1,status=?,proof=? WHERE seq=?",
                            (attempt,state,proof,seq))
        return {"status":state,"source":src,"target":dst,"proof":proof}

    def equivalence(self, src, dst):
        row = self.db.execute("SELECT proof,status FROM semantic_pair WHERE project=? AND src=? AND dst=?",
                              (self.project,src,dst)).fetchone()
        if row is None or row[1] != "proved":
            return None
        goal = bridge(self.definition(src)["schema"],self.definition(dst)["schema"])
        item = self.memory.replay(row[0])
        if item["record"]["profile"] != PROFILE or item["evidence"]["id"] != ml.contract(goal)["id"]:
            raise ValueError("semantic equivalence mismatch")
        return row[0]

    def transfer(self, source, dst):
        item = self.memory.replay(source)
        if item["record"]["profile"] != PROFILE:
            raise ValueError("same profile required")
        src = t.fingerprint(item["record"]["graph"])
        target = self.definition(dst)["schema"]
        proof = self.equivalence(src,dst)
        if proof is None:
            raise ValueError("no checked bridge")
        rid = c.admit(self.memory,target,{"kind":"kernel_compose","rule":"semantic_transport",
                                         "source":source,"bridge":proof})
        self.lab.add(rid)
        return rid

    def _transfer(self):
        # Enqueue one missing source/bridge combination and process the
        # least-served outstanding task, including after a restart.
        row = self.db.execute("""SELECT s.proof,p.dst FROM semantic_source s
          JOIN semantic_pair p ON s.project=p.project AND s.id=p.src
          WHERE s.project=? AND p.status='proved' AND NOT EXISTS(
          SELECT 1 FROM semantic_transfer x WHERE x.project=s.project
          AND x.source=s.proof AND x.dst=p.dst)
          AND NOT EXISTS(SELECT 1 FROM semantic_source k WHERE k.project=s.project AND k.id=p.dst)
          ORDER BY p.seq,s.proof LIMIT 1""",(self.project,)).fetchone()
        if row:
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO semantic_transfer(project,source,dst) VALUES (?,?,?)",
                                (self.project,*row))
        row = self.db.execute("""SELECT seq,source,dst FROM semantic_transfer
          WHERE project=? AND status='pending' ORDER BY turns,seq LIMIT 1""",(self.project,)).fetchone()
        if row is None:
            return None
        seq,source,dst = row
        proof = None
        try:
            proof = self.transfer(source,dst)
            state = "transferred"
        except tm.ReplayFailure as exc:
            status = exc.report.get("status","rejected")
            state = "pending" if status in ("deferred","unavailable") else "unresolved"
        except ValueError:
            state = "unsupported"
        with self.db:
            self.db.execute("UPDATE semantic_transfer SET status=?,turns=turns+1,proof=? WHERE seq=?",
                            (state,proof,seq))
        return {"status":state,"source":source,"target":dst,"proof":proof}

    def step(self):
        phase = self.db.execute("SELECT phase FROM semantic_clock WHERE project=?",(self.project,)).fetchone()[0]
        methods = (self.lab.step,self._scan,self._expand,self._work,self._transfer)
        event = methods[phase]()
        with self.db:
            self.db.execute("UPDATE semantic_clock SET phase=? WHERE project=?",((phase+1)%len(methods),self.project))
        return event or {"status":"idle","phase":phase}
