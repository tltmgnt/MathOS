"""Persistent, replay-gated theorem memory for structured Lean obligations.

Records are immutable content-addressed proof recipes, not assertions of truth.
Every usable read rechecks the exact goal in the pinned backend, including
transitive dependencies. Index matches are retrieval hints, never proofs.
"""
import hashlib
import json
import re
import sqlite3
from collections import Counter

from remetheon.memory import general_theorem, mathlib_adapter
from remetheon.memory.universal_ir import obligation

INIT_PROFILE = "lean-init-4.14.0"
MATHLIB_PROFILE = mathlib_adapter.PROFILE
_ID = re.compile(r"[0-9a-f]{64}\Z")


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _id(value):
    if type(value) is not str or not _ID.fullmatch(value):
        raise ValueError("invalid theorem record identity")
    return value


def _contract(profile, graph):
    if profile == INIT_PROFILE:
        return obligation(graph)
    if profile == MATHLIB_PROFILE:
        return mathlib_adapter.contract(graph)
    raise ValueError("unknown theorem profile")


_CONSTRUCTORS = {
    "and": ("And.intro", 2),
    "or_left": ("Or.inl", 1),
    "or_right": ("Or.inr", 1),
    "iff": ("Iff.intro", 2),
}


def _dependencies(recipe):
    if type(recipe) is not dict:
        raise ValueError("invalid proof recipe")
    kind = recipe.get("kind")
    if kind == "kernel_compose":
        from remetheon.memory.kernel_composition import dependencies
        return dependencies(recipe)
    if kind == "parameter_partition" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "implicit_root_strategy" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "dependent_strategy" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "polynomial_witness" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "univariate_qe" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "root_cover" and set(recipe) == {"kind", "certificate", "decision"} and type(recipe["decision"]) is bool:
        return []
    if kind == "preordering" and set(recipe) == {"kind", "certificate"}:
        return []
    if kind == "term" and set(recipe) == {"kind", "term"}:
        return []
    if kind == "scoped_apply" and set(recipe) == {"kind", "term", "arguments"}:
        args = recipe["arguments"]
        if type(args) is not list or not args:
            raise ValueError("scoped application requires theorem arguments")
        ids = [_id(x) for x in args]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate scoped theorem argument")
        return ids
    if kind == "strategy" and set(recipe) == {"kind", "strategy"}:
        return []
    if kind == "apply" and set(recipe) == {"kind", "function", "arguments"}:
        args = recipe["arguments"]
        if type(args) is not list or not args:
            raise ValueError("application requires theorem arguments")
        return list(dict.fromkeys(_id(x) for x in [recipe["function"], *args]))
    if kind == "specialize" and set(recipe) == {"kind", "function", "terms"}:
        terms = recipe["terms"]
        if type(terms) is not list or not terms:
            raise ValueError("specialization requires closed term arguments")
        return [_id(recipe["function"])]
    if kind == "congruence" and set(recipe) == {"kind", "context", "equality"}:
        return [_id(recipe["equality"])]
    if kind == "transitivity" and set(recipe) == {"kind", "left", "right"}:
        return list(dict.fromkeys(_id(x) for x in (recipe["left"], recipe["right"])))
    if kind == "construct" and set(recipe) == {"kind", "rule", "arguments"}:
        rule = recipe["rule"]
        if type(rule) is not str or rule not in _CONSTRUCTORS:
            raise ValueError("unknown proof constructor")
        args = recipe["arguments"]
        if type(args) is not list or len(args) != _CONSTRUCTORS[rule][1]:
            raise ValueError("invalid constructor arguments")
        return list(dict.fromkeys(_id(x) for x in args))
    raise ValueError("unknown proof recipe")


def _features(graph):
    """Index reachable symbols and constructor types, ignoring binder labels."""
    pending = [graph["root"]]
    seen, features = set(), set()
    while pending:
        i = pending.pop()
        if i in seen:
            continue
        seen.add(i)
        node = graph["nodes"][i]
        op = node["op"]
        features.add("op:" + op)
        if op == "const":
            features.add("const:" + node["name"])
        for key in ("left", "right", "arg", "fn", "domain", "body"):
            if key in node:
                pending.append(node[key])
        pending.extend(node.get("args", []))
    features.add("root:" + graph["nodes"][graph["root"]]["op"])
    return features


def _append(nodes, graph):
    """Copy a validated closed graph, adjusting only node references."""
    offset = len(nodes)
    for original in graph["nodes"]:
        node = dict(original)
        for key in ("left", "right", "arg", "fn", "domain", "body"):
            if key in node:
                node[key] += offset
        if "args" in node:
            node["args"] = [j + offset for j in node["args"]]
        nodes.append(node)
    return offset + graph["root"]


def _application(recipe, resolved):
    """Instantiate checked closed proof terms with exact type ascriptions.

    No textual substitution of variables and no introduction of axioms.
    Tactic-only recipes are replayable but not exportable as proof terms yet.
    """
    nodes = []
    roots = {}
    for rid in [recipe["function"], *recipe["arguments"]]:
        if rid in roots:
            continue
        item = resolved[rid]
        term = item["term"]
        if term is None:
            raise ValueError("composition requires exportable explicit proof terms")
        p = _append(nodes, term)
        t = _append(nodes, item["record"]["graph"])
        roots[rid] = len(nodes)
        nodes.append({"op": "ascribe", "left": p, "right": t})
    nodes.append({"op": "app", "fn": roots[recipe["function"]],
                  "args": [roots[x] for x in recipe["arguments"]]})
    return {"nodes": nodes, "root": len(nodes) - 1}


def _scoped_application(recipe, resolved):
    """Apply a closed conditional proof to freshly replayed theorem terms."""
    nodes = []
    fn = _append(nodes, recipe["term"])
    args = []
    for rid in recipe["arguments"]:
        item = resolved[rid]
        if item["term"] is None:
            raise ValueError("scoped application requires explicit proof terms")
        p = _append(nodes, item["term"])
        t = _append(nodes, item["record"]["graph"])
        args.append(len(nodes))
        nodes.append({"op": "ascribe", "left": p, "right": t})
    nodes.append({"op": "app", "fn": fn, "args": args})
    return {"nodes": nodes, "root": len(nodes)-1}


def _specialization(recipe, resolved):
    item = resolved[recipe["function"]]
    if item["term"] is None:
        raise ValueError("specialization requires an explicit proof term")
    nodes = []
    proof = _append(nodes, item["term"])
    typ = _append(nodes, item["record"]["graph"])
    fn = len(nodes)
    nodes.append({"op": "ascribe", "left": proof, "right": typ})
    args = [_append(nodes, term) for term in recipe["terms"]]
    nodes.append({"op": "app", "fn": fn, "args": args})
    return {"nodes": nodes, "root": len(nodes)-1}


def _construction(recipe, resolved):
    nodes = [{"op": "const", "name": _CONSTRUCTORS[recipe["rule"]][0]}]
    args = []
    for rid in recipe["arguments"]:
        item = resolved[rid]
        if item["term"] is None:
            raise ValueError("construction requires explicit proof terms")
        p = _append(nodes, item["term"])
        t = _append(nodes, item["record"]["graph"])
        args.append(len(nodes))
        nodes.append({"op": "ascribe", "left": p, "right": t})
    nodes.append({"op": "app", "fn": 0, "args": args})
    return {"nodes": nodes, "root": len(nodes) - 1}


def _equality_composition(recipe, resolved):
    """Build a closed congrArg or Eq.trans term with replayed dependencies."""
    congruence = recipe["kind"] == "congruence"
    nodes = [{"op": "const", "name": "congrArg" if congruence else "Eq.trans"}]
    args = [_append(nodes, recipe["context"])] if congruence else []
    ids = [recipe["equality"]] if congruence else [recipe["left"], recipe["right"]]
    for rid in ids:
        item = resolved[rid]
        if item["term"] is None:
            raise ValueError("equality composition requires an explicit proof term")
        g = item["record"]["graph"]
        if g["nodes"][g["root"]]["op"] != "eq":
            raise ValueError("closed equality dependency required")
        p, t = _append(nodes, item["term"]), _append(nodes, g)
        args.append(len(nodes))
        nodes.append({"op": "ascribe", "left": p, "right": t})
    nodes.append({"op": "app", "fn": 0, "args": args})
    return {"nodes": nodes, "root": len(nodes)-1}


class ReplayFailure(RuntimeError):
    """A replay attempt was not kernel checked; never a refutation."""
    def __init__(self, report):
        self.report = report
        message = "theorem replay: " + report.get("status", "unknown")
        diagnostic = report.get("diagnostic")
        if diagnostic:
            message += "\n" + str(diagnostic)
        super().__init__(message)


class TheoremMemory:
    """SQLite store, with no fixed record count or dependency-depth ceiling.

    Single trusted writer, trusted pinned backend. Quarantine affects all
    dependent usable reads. An index is rebuildable and is not proof evidence.
    """
    def __init__(self, path, *, lean=None, mathlib_root=None, timeout=None):
        self.lean, self.mathlib_root, self.timeout = lean, mathlib_root, timeout
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS theorem_record (
            id TEXT PRIMARY KEY, profile TEXT NOT NULL, goal_id TEXT NOT NULL,
            body TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS theorem_exact
            ON theorem_record(profile, goal_id, id);
        CREATE TABLE IF NOT EXISTS theorem_feature (
            profile TEXT NOT NULL, feature TEXT NOT NULL, id TEXT NOT NULL
                REFERENCES theorem_record(id),
            PRIMARY KEY(profile, feature, id)
        );
        CREATE TABLE IF NOT EXISTS theorem_dependency (
            parent TEXT NOT NULL REFERENCES theorem_record(id),
            child TEXT NOT NULL REFERENCES theorem_record(id),
            PRIMARY KEY(parent, child)
        );
        CREATE INDEX IF NOT EXISTS theorem_reverse_dependency
            ON theorem_dependency(child, parent);
        CREATE TABLE IF NOT EXISTS theorem_quarantine (
            id TEXT PRIMARY KEY REFERENCES theorem_record(id), reason TEXT NOT NULL
        );
        """)

    def close(self):
        self.db.close()

    def _load(self, rid):
        _id(rid)
        row = self.db.execute(
            "SELECT profile, goal_id, body FROM theorem_record WHERE id=?", (rid,)
        ).fetchone()
        if row is None:
            raise ValueError("missing theorem record")
        if self.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?", (rid,)).fetchone():
            raise ValueError("quarantined theorem record")
        profile, goal_id, raw = row
        body = json.loads(raw)
        if (type(body) is not dict or set(body) != {
                "version", "profile", "graph", "recipe", "dependencies"}
                or body["version"] != "theorem-memory/v1" or _digest(body) != rid
                or body["profile"] != profile
                or _contract(profile, body["graph"])["id"] != goal_id
                or _dependencies(body["recipe"]) != body["dependencies"]):
            raise ValueError("corrupt theorem identity or dependency recipe")
        return body

    def _verify(self, body, resolved):
        from remetheon.proof_analysis.research_cost import charge_check
        profile, graph, recipe = body["profile"], body["graph"], body["recipe"]
        claim = _contract(profile, graph)
        if any(resolved[d]["record"]["profile"] != profile for d in body["dependencies"]):
            raise ValueError("cross-profile proof composition is not certified")
        kind = recipe["kind"]
        if kind == "specialize":
            for arg in recipe["terms"]:
                # Validate each argument independently before appending it.
                _contract(profile, arg)
        if kind == "congruence":
            _contract(profile, recipe["context"])
        if kind == "scoped_apply":
            _contract(profile, recipe["term"])
        term = (recipe["term"] if kind == "term" else
                _application(recipe, resolved) if kind == "apply" else
                _scoped_application(recipe, resolved) if kind == "scoped_apply" else
                _construction(recipe, resolved) if kind == "construct" else
                _specialization(recipe, resolved) if kind == "specialize" else
                _equality_composition(recipe, resolved) if kind in ("congruence", "transitivity") else None)
        if kind == "kernel_compose":
            if profile != MATHLIB_PROFILE:
                raise ValueError("kernel composition requires pinned Mathlib")
            needed, pending = set(), list(body["dependencies"])
            while pending:
                dep = pending.pop()
                if dep not in needed:
                    needed.add(dep)
                    pending.extend(resolved[dep]["record"]["dependencies"])
            records = [{"id": rid, "body": item["record"]}
                       for rid, item in resolved.items() if rid in needed]
            kwargs = {"composition": {"recipe": recipe, "records": records}}
        elif kind == "parameter_partition":
            if profile != MATHLIB_PROFILE:
                raise ValueError("parameter partition requires pinned Mathlib")
            from remetheon.memory.kernel_parameter_partitions import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("parameter partition certificate targets a different goal")
            kwargs = {"parameter_partition": recipe["certificate"]}
        elif kind == "implicit_root_strategy":
            if profile != MATHLIB_PROFILE:
                raise ValueError("implicit root strategy requires pinned Mathlib")
            from remetheon.memory.kernel_implicit_root_strategies import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("implicit root strategy certificate targets a different goal")
            kwargs = {"implicit_root_strategy": recipe["certificate"]}
        elif kind == "dependent_strategy":
            if profile != MATHLIB_PROFILE:
                raise ValueError("dependent strategy requires pinned Mathlib")
            from remetheon.memory.kernel_dependent_strategies import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("dependent strategy certificate targets a different goal")
            kwargs = {"dependent_strategy": recipe["certificate"]}
        elif kind == "polynomial_witness":
            if profile != MATHLIB_PROFILE:
                raise ValueError("polynomial witness requires pinned Mathlib")
            from remetheon.memory.kernel_parameter_witnesses import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("polynomial witness certificate targets a different goal")
            kwargs = {"polynomial_witness": recipe["certificate"]}
        elif kind == "univariate_qe":
            if profile != MATHLIB_PROFILE:
                raise ValueError("univariate QE requires pinned Mathlib")
            from remetheon.memory.kernel_univariate_qe import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("univariate QE certificate targets a different goal")
            kwargs = {"univariate_qe": recipe["certificate"]}
        elif kind == "root_cover":
            if profile != MATHLIB_PROFILE:
                raise ValueError("root cover requires pinned Mathlib")
            from remetheon.memory.kernel_root_cover import translate
            expected, _ = translate(recipe["certificate"],recipe["decision"])
            if expected != graph:
                raise ValueError("root cover certificate targets a different goal")
            kwargs = {"root_cover": {"certificate":recipe["certificate"],"decision":recipe["decision"]}}
        elif kind == "preordering":
            if profile != MATHLIB_PROFILE:
                raise ValueError("preordering requires pinned Mathlib")
            from remetheon.memory.kernel_algebraic import translate
            expected, _ = translate(recipe["certificate"])
            if expected != graph:
                raise ValueError("preordering certificate targets a different goal")
            kwargs = {"preordering": recipe["certificate"]}
        else:
            kwargs = ({"strategy": recipe["strategy"]} if kind == "strategy"
                      else {"proof_term": term})
        if profile == INIT_PROFILE:
            charge_check()
            report = general_theorem.check(graph, lean=self.lean, timeout=self.timeout, **kwargs)
        elif self.mathlib_root is not None:
            charge_check()
            report = mathlib_adapter.check(graph, mathlib_root=self.mathlib_root,
                                          timeout=self.timeout, **kwargs)
        else:
            raise ReplayFailure({"status": "unavailable", "diagnostic": "Mathlib root missing"})
        if (report.get("status") != "kernel_checked" or
                any(report.get(k) != v for k, v in claim.items())):
            raise ReplayFailure(report)
        return {"record": body, "term": term, "evidence": report}

    def _resolve(self, roots):
        """Iterative postorder replay; a shared dependency is checked once per read."""
        resolved, active, stack = {}, set(), [(rid, None) for rid in reversed(roots)]
        while stack:
            rid, body = stack.pop()
            if rid in resolved:
                continue
            if body is not None:
                resolved[rid] = self._verify(body, resolved)
                active.remove(rid)
                continue
            if rid in active:
                raise ValueError("cyclic theorem dependency")
            body = self._load(rid)
            active.add(rid)
            stack.append((rid, body))
            stack.extend((d, None) for d in reversed(body["dependencies"]))
        return resolved

    def replay(self, rid):
        item = self._resolve([rid])[rid]
        return {"id": rid, **item}

    def admit(self, graph, recipe, *, profile=INIT_PROFILE):
        # Normalize caller-owned data before checking and storing.
        graph, recipe = json.loads(_json(graph)), json.loads(_json(recipe))
        claim = _contract(profile, graph)
        deps = _dependencies(recipe)
        body = {"version": "theorem-memory/v1", "profile": profile,
                "graph": graph, "recipe": recipe, "dependencies": deps}
        rid = _digest(body)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            resolved = self._resolve(deps)
            self._verify(body, resolved)
            if self.db.execute("SELECT 1 FROM theorem_quarantine WHERE id=?", (rid,)).fetchone():
                raise ValueError("cannot readmit quarantined theorem")
            self.db.execute("INSERT OR IGNORE INTO theorem_record VALUES (?, ?, ?, ?)",
                            (rid, profile, claim["id"], _json(body)))
            if self._load(rid) != body:
                raise ValueError("existing theorem record mismatch")
            self.db.executemany("INSERT OR IGNORE INTO theorem_feature VALUES (?, ?, ?)",
                                ((profile, f, rid) for f in _features(graph)))
            self.db.executemany("INSERT OR IGNORE INTO theorem_dependency VALUES (?, ?)",
                                ((rid, d) for d in deps))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return rid

    def compose(self, graph, function, arguments, *, profile=INIT_PROFILE):
        return self.admit(graph, {"kind": "apply", "function": function,
                                  "arguments": list(arguments)}, profile=profile)

    def specialize(self, graph, function, terms, *, profile=INIT_PROFILE):
        return self.admit(graph, {"kind": "specialize", "function": function,
                                  "terms": list(terms)}, profile=profile)

    def schema_candidates(self, *, profile=INIT_PROFILE):
        """Indexed outer-forall records; candidates still require replay."""
        if profile not in (INIT_PROFILE, MATHLIB_PROFILE):
            raise ValueError("unknown theorem profile")
        yield from (rid for (rid,) in self.db.execute(
            "SELECT id FROM theorem_feature WHERE profile=? AND feature='root:forall' ORDER BY id",
            (profile,)))

    def exact_candidates(self, graph, *, profile=INIT_PROFILE):
        claim = _contract(profile, graph)
        rows = self.db.execute(
            "SELECT id FROM theorem_record WHERE profile=? AND goal_id=? ORDER BY id",
            (profile, claim["id"]))
        yield from (rid for (rid,) in rows)

    def reuse_exact(self, graph, *, profile=INIT_PROFILE):
        """Return the first freshly replayed exact proof, or None if unavailable.

        Failure to find a usable proof is not a negative theorem.
        Use replay(id) to inspect individual replay failures.
        """
        claim = _contract(profile, graph)
        for rid in self.exact_candidates(graph, profile=profile):
            try:
                item = self.replay(rid)
            except (ValueError, ReplayFailure):
                continue
            if item["evidence"]["id"] == claim["id"]:
                return item
        return None

    def candidates(self, graph, *, profile=INIT_PROFILE):
        """Rank indexed overlap; this is neither unification nor equivalence."""
        _contract(profile, graph)
        scores = Counter()
        for feature in _features(graph):
            for rid, in self.db.execute(
                    "SELECT id FROM theorem_feature WHERE profile=? AND feature=?",
                    (profile, feature)):
                scores[rid] += 1
        yield from sorted(scores.items(), key=lambda item: (-item[1], item[0]))

    def quarantine(self, rid, reason):
        _id(rid)
        if type(reason) is not str or not reason.strip():
            raise ValueError("quarantine requires a reason")
        with self.db:
            if self.db.execute("SELECT 1 FROM theorem_record WHERE id=?", (rid,)).fetchone() is None:
                raise ValueError("missing theorem record")
            self.db.execute("INSERT OR IGNORE INTO theorem_quarantine VALUES (?, ?)", (rid, reason))

    def dependents(self, rid):
        """Direct indexed reverse edges, informational until full record replay."""
        _id(rid)
        yield from (parent for (parent,) in self.db.execute(
            "SELECT parent FROM theorem_dependency WHERE child=? ORDER BY parent", (rid,)))
