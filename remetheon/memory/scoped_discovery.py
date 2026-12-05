"""Scoped goal-directed proof plans with a durable breadth-first frontier.

Search is incomplete and syntactic. All local witnesses stay under explicit
binders; only exact closed goals can enter kernel-gated theorem memory.
No configured lifetime search or proof-depth ceiling. Per-round grants
bound instrumented work and checker dispatches, not all CPU or storage.
"""
import json
from copy import deepcopy

from remetheon.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _contract, _digest
from remetheon.proof_analysis.research_cost import charge_work, limit_discovery_cost
from remetheon.proof_analysis.tga_engine import ResourceLimitError

_REFS = ("left", "right", "arg", "fn", "domain", "body")
_BIND = {"forall", "exists", "lambda"}


def _emit(nodes, node):
    charge_work(1 + sum(k in node for k in _REFS) + len(node.get("args", ())))
    nodes.append(node)
    return len(nodes) - 1


def _fresh(nodes):
    charge_work(len(nodes))
    return 1 + max((n.get("binder", -1) for n in nodes), default=-1)


def substitute_open(nodes, root, binder, replacement):
    """Append capture-avoiding substitution in one topological node arena.

    The inputs are indices of already validated syntax in the same arena.
    Bound variables are alpha-renamed to globally fresh identifiers;
    free variables of the replacement retain their original identifiers.
    Domains are outside their binder's scope. The result can be open and
    is not independently evidence. Callers close and validate their goals.
    On failure the caller must discard the working arena.
    """
    size = len(nodes)
    if (type(binder) is not int or binder < 0 or
            any(type(i) is not int or not 0 <= i < size for i in (root, replacement))):
        raise ValueError("invalid substitution input")
    fresh = _fresh(nodes)
    memo, plans = {}, {}
    start = (root, ())
    pending = [(start, False)]
    while pending:
        charge_work(1)
        key, done = pending.pop()
        if key in memo:
            continue
        i, scope = key
        node = nodes[i]
        env = dict(scope)
        if node["op"] == "var":
            b = node["binder"]
            if b in env:
                memo[key] = _emit(nodes, {"op": "var", "binder": env[b]})
            elif b == binder:
                memo[key] = replacement
            else:
                memo[key] = i
            continue
        if not done:
            out = dict(node)
            body_scope = scope
            if node["op"] in _BIND:
                out["binder"] = fresh
                fresh += 1
                body_scope = scope + ((node["binder"], out["binder"]),)
            refs = {k: (node[k], body_scope if k == "body" else scope)
                    for k in _REFS if k in node}
            args = [(j, scope) for j in node.get("args", ())]
            charge_work(len(refs) + len(args))
            plans[key] = (out, refs, args)
            pending.append((key, True))
            pending.extend((child, False) for child in list(refs.values()) + args)
        else:
            out, refs, args = plans.pop(key)
            for k, child in refs.items():
                out[k] = memo[child]
            if "args" in out:
                out["args"] = [memo[child] for child in args]
            memo[key] = _emit(nodes, out)
    return memo[start]


def _equal(nodes, left, right):
    """Exact syntactic equality modulo lexical alpha-renaming, on open terms."""
    pending, seen = [(left, right, (), ())], set()
    while pending:
        charge_work(1)
        i, j, ls, rs = key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        a, b = nodes[i], nodes[j]
        if a["op"] != b["op"]:
            return False
        if a["op"] == "var":
            def identity(x, scope):
                for depth, v in enumerate(reversed(scope)):
                    charge_work(1)
                    if v == x:
                        return ("bound", depth)
                return ("free", x)
            if identity(a["binder"], ls) != identity(b["binder"], rs):
                return False
            continue
        if ({k: v for k, v in a.items() if k not in (*_REFS, "args", "binder")} !=
                {k: v for k, v in b.items() if k not in (*_REFS, "args", "binder")}):
            return False
        if len(a.get("args", ())) != len(b.get("args", ())):
            return False
        for k in _REFS:
            if k in a:
                x, y = ls, rs
                if k == "body" and a["op"] in _BIND:
                    x, y = ls + (a["binder"],), rs + (b["binder"],)
                pending.append((a[k], b[k], x, y))
        pending.extend((x, y, ls, rs) for x, y in zip(a.get("args", ()), b.get("args", ())))
    return True


def _ascribe(state, term, goal):
    state["values"].append(_emit(state["nodes"], {"op": "ascribe", "left": term, "right": goal}))


def _branch(state):
    charge_work(1)
    return deepcopy(state)


def _expand(state):
    """One atomic proof-plan expansion; all successors are untrusted syntax."""
    state = _branch(state)
    task = state["tasks"].pop()
    nodes = state["nodes"]
    if task[0] == "build":
        _, goal, kind, data, count = task
        args = state["values"][-count:] if count else []
        if count:
            del state["values"][-count:]
        if kind == "lambda":
            binder, domain = data
            term = _emit(nodes, {"op": "lambda", "binder": binder,
                                 "domain": domain, "body": args[0]})
        else:
            fn = (_emit(nodes, {"op": "const", "name": data})
                  if kind == "const" else data)
            term = _emit(nodes, {"op": "app", "fn": fn, "args": args})
        _ascribe(state, term, goal)
        return [state]

    _, goal, context = task
    n = nodes[goal]
    out = []

    def literal(term):
        s = _branch(state)
        _ascribe(s, term(s["nodes"]), goal)
        out.append(s)

    def rule(kind, data, goals, ctx=context):
        s = _branch(state)
        s["tasks"].append(["build", goal, kind, data, len(goals)])
        s["tasks"].extend(["solve", g, ctx] for g in reversed(goals))
        out.append(s)

    for typ, witness in context:
        if _equal(nodes, typ, goal):
            literal(lambda arena, witness=witness: witness)
    if n["op"] == "const" and n["name"] == "True":
        literal(lambda arena: _emit(arena, {"op": "const", "name": "True.intro"}))
    if n["op"] == "eq" and _equal(nodes, n["left"], n["right"]):
        def refl(arena):
            fn = _emit(arena, {"op": "const", "name": "Eq.refl"})
            return _emit(arena, {"op": "app", "fn": fn, "args": [n["left"]]})
        literal(refl)
    # Equality preservation through a single application argument. Use a
    # typed local witness for the lambda domain, and an explicit local
    # equality proof. The kernel validates the entire congrArg term.
    if n["op"] == "eq":
        left, right = nodes[n["left"]], nodes[n["right"]]
        if (left["op"] == right["op"] == "app"
                and len(left["args"]) == len(right["args"])
                and _equal(nodes, left["fn"], right["fn"])):
            differing = [i for i, (a, b) in enumerate(zip(left["args"], right["args"]))
                         if not _equal(nodes, a, b)]
            if len(differing) == 1:
                pos = differing[0]
                x, y = left["args"][pos], right["args"][pos]
                for typ, eq_proof in context:
                    equality = nodes[typ]
                    if (equality["op"] != "eq"
                            or not _equal(nodes, equality["left"], x)
                            or not _equal(nodes, equality["right"], y)):
                        continue
                    for domain, witness in context:
                        if not _equal(nodes, witness, x):
                            continue
                        def congruence(arena, domain=domain, eq_proof=eq_proof):
                            binder = _fresh(arena)
                            variable = _emit(arena, {"op": "var", "binder": binder})
                            args = list(left["args"])
                            args[pos] = variable
                            body = _emit(arena, {"op": "app", "fn": left["fn"], "args": args})
                            function = _emit(arena, {"op": "lambda", "binder": binder,
                                                     "domain": domain, "body": body})
                            fn = _emit(arena, {"op": "const", "name": "congrArg"})
                            return _emit(arena, {"op": "app", "fn": fn,
                                                 "args": [function, eq_proof]})
                        literal(congruence)
    if n["op"] in ("forall", "arrow"):
        s = _branch(state)
        arena = s["nodes"]
        fresh = _fresh(arena)
        domain = n["domain"] if n["op"] == "forall" else n["left"]
        witness = _emit(arena, {"op": "var", "binder": fresh})
        body = (substitute_open(arena, n["body"], n["binder"], witness)
                if n["op"] == "forall" else n["right"])
        s["tasks"].append(["build", goal, "lambda", [fresh, domain], 1])
        s["tasks"].append(["solve", body, context + [[domain, witness]]])
        out.append(s)
    elif n["op"] in ("and", "or"):
        if n["op"] == "and":
            rule("const", "And.intro", [n["left"], n["right"]])
        else:
            rule("const", "Or.inl", [n["left"]])
            rule("const", "Or.inr", [n["right"]])
    elif n["op"] == "exists":
        for typ, witness in context:
            if _equal(nodes, typ, n["domain"]):
                s = _branch(state)
                body = substitute_open(s["nodes"], n["body"], n["binder"], witness)
                # Preload the witness before synthesizing the dependent proof.
                s["values"].append(witness)
                s["tasks"].append(["build", goal, "const", "Exists.intro", 2])
                s["tasks"].append(["solve", body, context])
                out.append(s)

    for typ, witness in context:
        t = nodes[typ]
        if t["op"] == "arrow" and _equal(nodes, t["right"], goal):
            rule("witness", witness, [t["left"]])
        elif t["op"] == "forall":
            # Instantiate a dependent function at a known typed local term.
            # Keep the resulting term local; a fresh exact kernel check is
            # still required for the complete closed proof.
            for arg_type, arg in context:
                if not _equal(nodes, t["domain"], arg_type):
                    continue
                s = _branch(state)
                arena = s["nodes"]
                result = substitute_open(arena, t["body"], t["binder"], arg)
                if _equal(arena, result, goal):
                    term = _emit(arena, {"op": "app", "fn": witness, "args": [arg]})
                    _ascribe(s, term, goal)
                    out.append(s)
        elif t["op"] == "and":
            for side, name in (("left", "And.left"), ("right", "And.right")):
                if _equal(nodes, t[side], goal):
                    def project(arena, name=name, witness=witness):
                        fn = _emit(arena, {"op": "const", "name": name})
                        return _emit(arena, {"op": "app", "fn": fn, "args": [witness]})
                    literal(project)
    return out


class ScopedProofResearch:
    """Durable FIFO of partially constructed proof plans, single trusted writer.

    Each complete expansion is checkpointed. An interrupted expansion may
    be recomputed; incomplete proof plans and stored admissions are not
    evidence. No checker is called without the caller's current allowance.
    """
    def __init__(self, memory, graph, *, profile=INIT_PROFILE):
        self.memory, self.db, self.profile = memory, memory.db, profile
        self.graph = json.loads(json.dumps(graph))
        self.claim = _contract(profile, self.graph)
        self.project = _digest({"schema": "mathos.scoped-proof-research/v1",
                                "profile": profile, "goal": self.claim["id"]})
        self._idle()
        self.db.execute("""CREATE TABLE IF NOT EXISTS scoped_proof_research(
            project TEXT PRIMARY KEY, state TEXT NOT NULL, checksum TEXT NOT NULL)""")
        state = {"queue": [{"nodes": self.graph["nodes"],
                            "tasks": [["solve", self.graph["root"], []]], "values": []}],
                 "steps": 0, "rounds": 0, "proof": None}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO scoped_proof_research VALUES(?,?,?)",
                            (self.project, json.dumps(state), _digest(state)))
        self._load()

    def _idle(self):
        if self.db.in_transaction:
            raise ValueError("scoped search requires idle single-writer memory")

    def _load(self):
        self._idle()
        row = self.db.execute("SELECT state,checksum FROM scoped_proof_research WHERE project=?",
                              (self.project,)).fetchone()
        if row is None:
            raise ValueError("missing scoped proof checkpoint")
        state = json.loads(row[0])
        if (_digest(state) != row[1] or set(state) != {"queue", "steps", "rounds", "proof"}
                or type(state["queue"]) is not list
                or any(type(state[k]) is not int or state[k] < 0 for k in ("steps", "rounds"))
                or (state["proof"] is not None and type(state["proof"]) is not str)):
            raise ValueError("invalid scoped proof checkpoint")
        return state, row[1]

    def _save(self, state, previous):
        self._idle()
        checksum = _digest(state)
        with self.db:
            changed = self.db.execute(
                "UPDATE scoped_proof_research SET state=?,checksum=? WHERE project=? AND checksum=?",
                (json.dumps(state), checksum, self.project, previous)).rowcount
            if changed != 1:
                raise ValueError("scoped proof checkpoint changed")
        return checksum

    def snapshot(self):
        state, _ = self._load()
        return {"project": self.project, "goal": self.claim["id"], "steps": state["steps"],
                "rounds": state["rounds"], "frontier": len(state["queue"]),
                "pending_proof": state["proof"]}

    def advance(self, *, work_cap, check_cap):
        if any(type(v) is not int or v < 0 for v in (work_cap, check_cap)):
            raise ValueError("invalid scoped proof allowance")
        state, previous = self._load()
        state["rounds"] += 1
        result = {"status": "unresolved"}
        with limit_discovery_cost(work_cap=work_cap, check_cap=check_cap) as allowance:
            try:
                while state["proof"] is not None or state["queue"]:
                    charge_work(1)
                    if state["proof"] is not None:
                        item = self.memory.replay(state["proof"])
                        if (item["record"]["graph"] != self.graph or
                                item["record"]["profile"] != self.profile or
                                item["term"] is None or
                                item["evidence"].get("status") != "kernel_checked" or
                                any(item["evidence"].get(k) != v for k, v in self.claim.items())):
                            raise ValueError("scoped proof replay mismatch")
                        result = {"status": "kernel_checked", "proof": state["proof"]}
                        break
                    plan = state["queue"][0]
                    if plan["tasks"]:
                        successors = _expand(plan)
                        state["queue"] = state["queue"][1:] + successors
                    else:
                        if len(plan["values"]) != 1:
                            raise ValueError("invalid completed plan")
                        term = {"nodes": plan["nodes"], "root": plan["values"][0]}
                        charge_work(len(term["nodes"]))
                        _contract(self.profile, term)
                        try:
                            state["proof"] = self.memory.admit(
                                self.graph, {"kind": "term", "term": term}, profile=self.profile)
                        except ReplayFailure as exc:
                            if exc.report.get("status") != "rejected":
                                raise
                        state["queue"] = state["queue"][1:]
                    state["steps"] += 1
                    previous = self._save(state, previous)
            except ResourceLimitError:
                result = {"status": "deferred", "reason": "resource_limit"}
            except ReplayFailure as exc:
                result = {"status": "deferred", "reason": "checker_" +
                          exc.report.get("status", "unknown")}
            except ValueError:
                result = {"status": "deferred", "reason": "invalid_input_or_replay"}
            self._save(state, previous)
            usage = allowance.snapshot()
        return {**self.snapshot(), "result": result, "usage": usage}
