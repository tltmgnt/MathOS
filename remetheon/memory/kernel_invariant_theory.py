"""Persistent, kernel-checked algebraic law and invariant discovery.

The finite reviewed grammar proposes laws and guarded polymorphic theorems.
Neither a successful sample nor a law of one carrier establishes a generic law.
"""
from itertools import combinations
from remetheon.memory import autonomous_kernel_theory as t
from remetheon.memory import kernel_composition as c
from remetheon.memory import mathlib_adapter as ml
from remetheon.memory import theorem_memory as tm

PROFILE = tm.MATHLIB_PROFILE
CARRIERS = ("Nat", "Int", "Real")
OPERATIONS = {"add": "HAdd.hAdd", "mul": "HMul.hMul", "min": "min", "max": "max"}
SYMBOLS = {
    "HAdd.hAdd":"add", "Nat.add":"add", "Int.add":"add",
    "HMul.hMul":"mul", "Nat.mul":"mul", "Int.mul":"mul",
    "min":"min", "Nat.min":"min", "max":"max", "Nat.max":"max",
}
LAWS = ("assoc", "comm", "idem", "left_unit", "right_unit", "left_cancel", "right_cancel")
INVARIANTS = {"commuting_translations":("assoc","comm"),
              "idempotent_translation":("assoc","idem")}
GUARD_LAWS = ("assoc","comm","idem")
STRUCTURES = {"semigroup":("assoc",), "commutative_semigroup":("assoc","comm"),
              "band":("assoc","idem"), "semilattice_operation":("assoc","comm","idem"),
              "monoid":("assoc","left_unit","right_unit"),
              "commutative_monoid":("assoc","comm","left_unit","right_unit")}


class Graph:
    def __init__(self):
        self.nodes = []
        self.next_binder = 0

    def node(self, op, **kwargs):
        self.nodes.append({"op":op, **kwargs})
        return len(self.nodes)-1

    def copy(self, graph):
        return tm._append(self.nodes,graph)

    def var(self):
        b = self.next_binder
        self.next_binder += 1
        return self.node("var",binder=b)

    def bind(self, op, var, domain, body):
        return self.node(op,binder=self.nodes[var]["binder"],domain=domain,body=body)

    def app(self, fn, *args):
        return self.node("app",fn=fn,args=list(args))

    def binary(self, op, left, right):
        return self.node(op,left=left,right=right)

    def all(self, domain, variables, body):
        for v in reversed(variables):
            body = self.bind("forall",v,domain,body)
        return body

    def finish(self, root):
        from remetheon.memory.proof_discovery import subgraph
        graph = subgraph({"nodes":self.nodes,"root":root},root)
        ml.contract(graph)
        return graph


def carrier(name):
    if name not in CARRIERS:
        raise ValueError("unsupported concrete carrier")
    return t.domain(name)


def operation(name, op):
    if op not in OPERATIONS:
        raise ValueError("unsupported binary operation")
    g = Graph()
    a = g.copy(carrier(name))
    x,y = g.var(),g.var()
    body = g.app(g.node("const",name=OPERATIONS[op]),x,y)
    body = g.binary("ascribe",body,a)
    return g.finish(g.bind("lambda",x,a,g.bind("lambda",y,a,body)))


def _law(g, a, op, law, unit=None):
    x,y,z = g.var(),g.var(),g.var()
    f = lambda p,q:g.app(op,p,q)
    eq = lambda p,q:g.binary("eq",p,q)
    if law == "assoc":
        return g.all(a,[x,y,z],eq(f(f(x,y),z),f(x,f(y,z))))
    if law == "comm":
        return g.all(a,[x,y],eq(f(x,y),f(y,x)))
    if law == "idem":
        return g.all(a,[x],eq(f(x,x),x))
    if law in ("left_unit","right_unit") and unit is not None:
        return g.all(a,[x],eq(f(unit,x) if law=="left_unit" else f(x,unit),x))
    if law in ("left_cancel","right_cancel"):
        left,right = (f(x,y),f(x,z)) if law=="left_cancel" else (f(y,x),f(z,x))
        return g.all(a,[x,y,z],g.binary("arrow",eq(left,right),eq(y,z)))
    raise ValueError("unsupported law or missing distinguished unit")


def concrete_law(name, op, law):
    g = Graph()
    a,fn = g.copy(carrier(name)),g.copy(operation(name,op))
    unit = None
    if law in ("left_unit","right_unit"):
        if op not in ("add","mul"):
            raise ValueError("no reviewed unit for this operation")
        unit = g.node("nat",value=0 if op=="add" else 1)
        if name!="Nat":
            unit = g.binary("ascribe",g.app(g.node("const",name="Nat.cast"),unit),a)
    return g.finish(_law(g,a,fn,law,unit))


def _op_type(g,a):
    return g.binary("arrow",a,g.binary("arrow",a,a))


def guard_sets():
    """Enumerate every subset of the reviewed universal-law vocabulary."""
    for size in range(len(GUARD_LAWS)+1):
        yield from combinations(GUARD_LAWS,size)


def _guards(laws):
    if (type(laws) not in (tuple,list) or any(type(x) is not str for x in laws)
            or tuple(laws) not in guard_sets()):
        raise ValueError("noncanonical or unknown guard vocabulary")
    return tuple(laws)


def abstract_invariant(name, laws=None):
    """Quantify a carrier and binary operation under candidate hypotheses."""
    if type(name) is not str or name not in INVARIANTS:
        raise ValueError("unknown invariant grammar")
    laws = _guards(INVARIANTS[name] if laws is None else laws)
    g = Graph()
    universe = g.node("type",level=0)
    a,op = g.var(),g.var()
    x,y,z = g.var(),g.var(),g.var()
    f = lambda p,q:g.app(op,p,q)
    if name == "commuting_translations":
        body = g.all(a,[x,y,z],g.binary("eq",f(x,f(y,z)),f(y,f(x,z))))
    else:
        body = g.all(a,[x,z],g.binary("eq",f(x,f(x,z)),f(x,z)))
    for law in reversed(laws):
        body = g.binary("arrow",_law(g,a,op,law),body)
    return g.finish(g.bind("forall",a,universe,g.bind("forall",op,_op_type(g,a),body)))


def abstract_homomorphism():
    """A homomorphism carries idempotent elements to idempotent elements."""
    g = Graph()
    universe = g.node("type",level=0)
    a,b,op,oq,f = [g.var() for _ in range(5)]
    x,y,z = g.var(),g.var(),g.var()
    lhs = g.app(f,g.app(op,x,y))
    rhs = g.app(oq,g.app(f,x),g.app(f,y))
    preserves = g.all(a,[x,y],g.binary("eq",lhs,rhs))
    premise = g.binary("eq",g.app(op,z,z),z)
    target = g.binary("eq",g.app(oq,g.app(f,z),g.app(f,z)),g.app(f,z))
    body = g.binary("arrow",preserves,g.all(a,[z],g.binary("arrow",premise,target)))
    for var,domain in reversed([(a,universe),(b,universe),(op,_op_type(g,a)),
                                (oq,_op_type(g,b)),(f,g.binary("arrow",a,b))]):
        body = g.bind("forall",var,domain,body)
    return g.finish(body)


def abstract_proof(graph, name):
    """Reviewed closed proof terms, bound to exact generated obligations."""
    if name == "homomorphism_idempotence":
        expected = abstract_homomorphism()
        proof = ("exact (fun A B op oq f h x hx => "
                 "Eq.trans (Eq.symm (h x x)) (congrArg f hx))")
    elif name == "commuting_translations":
        expected = abstract_invariant(name)
        proof = ("exact (fun A op ha hc a b x => "
                 "Eq.trans (Eq.symm (ha a b x)) "
                 "(Eq.trans (congrArg (fun y => op y x) (hc a b)) (ha b a x)))")
    elif name == "idempotent_translation":
        expected = abstract_invariant(name)
        proof = ("exact (fun A op ha hi a x => "
                 "Eq.trans (Eq.symm (ha a a x)) (congrArg (fun y => op y x) (hi a)))")
    else:
        raise ValueError("unknown abstract theorem")
    if graph != expected:
        raise ValueError("abstract recipe targets a different goal")
    return proof


def guard_proof(graph, name, laws):
    """Every proposed sufficient hypothesis set has its own checked theorem."""
    laws = _guards(laws)
    if graph != abstract_invariant(name,laws):
        raise ValueError("guard recipe targets a different goal")
    if set(INVARIANTS[name]).issubset(laws):
        hypotheses = " ".join("h_"+law for law in laws)
        params = "a b x" if name=="commuting_translations" else "a x"
        body = ("Eq.trans (Eq.symm (h_assoc a b x)) "
                "(Eq.trans (congrArg (fun y => op y x) (h_comm a b)) (h_assoc b a x))"
                if name=="commuting_translations" else
                "Eq.trans (Eq.symm (h_assoc a a x)) (congrArg (fun y => op y x) (h_idem a))")
        return "exact (fun A op "+hypotheses+" "+params+" => "+body+")"
    return "intros; first | rfl | assumption | (solve_by_elim; done) | (simp_all; done)"


def _guard_name(name,laws):
    return name+":"+(",".join(laws))


def _parse_guard(key):
    name,raw = key.split(":",1)
    laws = _guards(raw.split(",") if raw else [])
    if name not in INVARIANTS:
        raise ValueError("unknown invariant")
    return name,laws


def probe_proof(graph, name, op, law):
    if graph != concrete_law(name,op,law):
        raise ValueError("law recipe targets a different goal")
    # Each alternative must close the goal. The result is independently
    # checked by Lean; failure does not establish the negation of a law.
    return "intros; first | rfl | (simp; done) | (ring; done) | exact?"


def invariant_target(name, op, invariant):
    """Remove the law assumptions from the concrete specialization's goal.

    This is only a candidate. The caller must apply each checked premise.
    """
    graph = t.instance(abstract_invariant(invariant),[carrier(name),operation(name,op)])
    from remetheon.memory.proof_discovery import subgraph
    root = graph["root"]
    for _ in INVARIANTS[invariant]:
        root = graph["nodes"][root]["right"]
    return graph,subgraph(graph,root)


def discover(graph):
    """Mine reviewed operator/carrier occurrences from reachable theorem syntax."""
    from remetheon.memory.proof_discovery import subgraph
    ml.contract(graph)
    nodes = subgraph(graph,graph["root"])["nodes"]
    names = {n["name"] for n in nodes if n["op"]=="const"}
    for a in CARRIERS:
        if a in names:
            for op in OPERATIONS:
                if any(SYMBOLS.get(symbol)==op for symbol in names):
                    yield a,op


class InvariantLab:
    """Single-coordinator durable law and invariant exploration frontier."""
    def __init__(self,path,memory):
        import sqlite3
        self.memory = memory
        self.db = sqlite3.connect(path,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS algebraic_scan(
          proof TEXT PRIMARY KEY, status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS algebraic_seed(
          carrier TEXT NOT NULL, operation TEXT NOT NULL, proof TEXT NOT NULL,
          PRIMARY KEY(carrier,operation,proof));
        CREATE TABLE IF NOT EXISTS algebraic_task(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, carrier TEXT NOT NULL,
          operation TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending', turns INTEGER NOT NULL DEFAULT 0,
          proof TEXT, UNIQUE(carrier,operation,kind,name));
        CREATE TABLE IF NOT EXISTS algebraic_clock(
          id INTEGER PRIMARY KEY CHECK(id=1), phase INTEGER NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO algebraic_clock VALUES (1,0)")
            self.db.execute("INSERT OR IGNORE INTO algebraic_task(carrier,operation,kind,name) VALUES ('','','abstract','homomorphism_idempotence')")

    def close(self):
        self.db.close()

    def seed(self, proof):
        item = self.memory.replay(proof)
        if item["record"]["profile"]!=PROFILE:
            raise ValueError("same-profile theorem required")
        discovered = list(discover(item["record"]["graph"]))
        with self.db:
            for a,op in discovered:
                self.db.execute("INSERT OR IGNORE INTO algebraic_seed VALUES (?,?,?)",(a,op,proof))
                tasks = [("law",law) for law in LAWS
                         if law not in ("left_unit","right_unit") or op in ("add","mul")]
                tasks += [("invariant",law) for law in INVARIANTS]
                tasks += [("structure",law) for law in STRUCTURES
                          if op in ("add","mul") or "left_unit" not in STRUCTURES[law]]
                self.db.executemany("""INSERT OR IGNORE INTO algebraic_task(carrier,operation,kind,name)
                    VALUES (?,?,?,?)""",((a,op,kind,name) for kind,name in tasks))
            if discovered:
                self.db.executemany("""INSERT OR IGNORE INTO algebraic_task(carrier,operation,kind,name)
                     VALUES ('','','hypothesis',?)""",
                    ((_guard_name(name,laws),) for name in INVARIANTS for laws in guard_sets()))
            self.db.execute("INSERT OR REPLACE INTO algebraic_scan VALUES (?,'scanned')",(proof,))
        return discovered

    def _scan(self):
        for rid, in self.memory.db.execute("SELECT id FROM theorem_record WHERE profile=? ORDER BY id",(PROFILE,)):
            if self.db.execute("SELECT 1 FROM algebraic_scan WHERE proof=?",(rid,)).fetchone():
                continue
            try:
                found = self.seed(rid)
            except tm.ReplayFailure as exc:
                status = exc.report.get("status","rejected")
                if status in ("deferred","unavailable"):
                    return {"status":status,"source":rid}
                found = []
            except ValueError:
                found = []
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO algebraic_scan VALUES (?,'unusable')",(rid,))
            return {"status":"scanned","source":rid,"operations":found}
        return None

    def _expected(self,a,op,kind,name):
        if kind=="law":
            return concrete_law(a,op,name)
        if kind=="invariant":
            return invariant_target(a,op,name)[1]
        if kind=="abstract" and name=="homomorphism_idempotence":
            return abstract_homomorphism()
        if kind=="hypothesis":
            invariant,laws = _parse_guard(name)
            return abstract_invariant(invariant,laws)
        if kind=="structure":
            g = Graph()
            roots = [g.copy(concrete_law(a,op,law)) for law in STRUCTURES[name]]
            body = roots[-1]
            for root in reversed(roots[:-1]):
                body = g.binary("and",root,body)
            return g.finish(body)
        raise ValueError("unknown task")

    def result(self,a,op,kind,name):
        row = self.db.execute("""SELECT state,proof FROM algebraic_task
            WHERE carrier=? AND operation=? AND kind=? AND name=?""",(a,op,kind,name)).fetchone()
        if row is None or row[0]!="proved":
            return None
        item = self.memory.replay(row[1])
        if item["record"]["profile"]!=PROFILE or item["evidence"]["id"]!=ml.contract(self._expected(a,op,kind,name))["id"]:
            raise ValueError("algebraic task proof mismatch")
        return row[1]

    def sufficient_guards(self,invariant):
        """Return inclusion-minimal *among the successfully checked* guard sets.

        Unresolved smaller sets do not prove necessity or logical minimality.
        Every selected proof is freshly replayed.
        """
        if invariant not in INVARIANTS:
            raise ValueError("unknown invariant")
        checked = []
        for laws in guard_sets():
            rid = self.result("","","hypothesis",_guard_name(invariant,laws))
            if rid is not None and not any(set(previous).issubset(laws) for previous,_ in checked):
                checked.append((laws,rid))
        return checked

    def _premises(self,a,op,laws):
        result = [self.result(a,op,"law",law) for law in laws]
        return result if all(result) else None

    def _conjoin(self,a,op,laws,proofs):
        if len(laws)==1:
            return proofs[0]
        tail = self._conjoin(a,op,laws[1:],proofs[1:])
        g = Graph()
        left = g.copy(concrete_law(a,op,laws[0]))
        right = g.copy(self.memory.replay(tail)["record"]["graph"])
        goal = g.finish(g.binary("and",left,right))
        return c.admit(self.memory,goal,{"kind":"kernel_compose","rule":"construct",
                                        "constructor":"and","arguments":[proofs[0],tail]})

    def _prove(self,a,op,kind,name):
        if kind=="law":
            return c.admit(self.memory,concrete_law(a,op,name),
                           {"kind":"kernel_compose","rule":"algebraic_probe","carrier":a,"operation":op,"law":name})
        if kind=="abstract":
            return c.admit(self.memory,abstract_homomorphism(),
                           {"kind":"kernel_compose","rule":"abstract_algebra","name":name})
        if kind=="hypothesis":
            invariant,laws = _parse_guard(name)
            return c.admit(self.memory,abstract_invariant(invariant,laws),
                           {"kind":"kernel_compose","rule":"algebraic_guards",
                            "name":invariant,"laws":list(laws)})
        laws = INVARIANTS[name] if kind=="invariant" else STRUCTURES[name]
        premises = self._premises(a,op,laws)
        if premises is None:
            return None
        if kind=="structure":
            # Construct the exact catalog graph (including its node order),
            # not just an alpha-equivalent tree from the recursive tail.
            if len(laws)==1:
                return premises[0]
            tail = self._conjoin(a,op,laws[1:],premises[1:])
            return c.admit(self.memory,self._expected(a,op,kind,name),
                           {"kind":"kernel_compose","rule":"construct","constructor":"and",
                            "arguments":[premises[0],tail]})
        generic = c.admit(self.memory,abstract_invariant(name),
                          {"kind":"kernel_compose","rule":"abstract_algebra","name":name})
        specialized,target = invariant_target(a,op,name)
        inst = c.admit(self.memory,specialized,{"kind":"kernel_compose","rule":"specialize",
                                              "function":generic,"terms":[carrier(a),operation(a,op)]})
        return c.admit(self.memory,target,{"kind":"kernel_compose","rule":"apply",
                                          "function":inst,"arguments":premises})

    def _work(self):
        rows = self.db.execute("""SELECT seq,carrier,operation,kind,name FROM algebraic_task
           WHERE state='pending' ORDER BY turns,seq""").fetchall()
        for seq,a,op,kind,name in rows:
            if kind in ("invariant","structure"):
                laws = INVARIANTS[name] if kind=="invariant" else STRUCTURES[name]
                states = [self.db.execute("""SELECT state FROM algebraic_task WHERE carrier=?
                      AND operation=? AND kind='law' AND name=?""",(a,op,law)).fetchone() for law in laws]
                if any(row is None or row[0]=="unresolved" for row in states):
                    with self.db:
                        self.db.execute("UPDATE algebraic_task SET state='unresolved' WHERE seq=?",(seq,))
                    return {"status":"unresolved","kind":kind,"name":name,"carrier":a,"operation":op}
                if any(row[0]!="proved" for row in states):
                    continue
            proof = None
            try:
                proof = self._prove(a,op,kind,name)
                state = "proved" if proof else "pending"
            except tm.ReplayFailure as exc:
                state = "pending" if exc.report.get("status") in ("deferred","unavailable") else "unresolved"
            except ValueError:
                state = "unresolved"
            with self.db:
                self.db.execute("UPDATE algebraic_task SET state=?,turns=turns+1,proof=? WHERE seq=?",
                                (state,proof,seq))
            return {"status":state,"kind":kind,"name":name,"carrier":a,"operation":op,"proof":proof}
        return None

    def step(self):
        phase = self.db.execute("SELECT phase FROM algebraic_clock WHERE id=1").fetchone()[0]
        methods = (self._scan,self._work) if phase==0 else (self._work,self._scan)
        event = methods[0]()
        if event is None:
            event = methods[1]()
        with self.db:
            self.db.execute("UPDATE algebraic_clock SET phase=? WHERE id=1",(1-phase,))
        return event or {"status":"idle"}
