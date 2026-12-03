"""Bounded, non-executing source candidates for the raw consumer inventory.

These are syntactic candidates, not an interprocedural Python interpreter.
Runtime rebinding, import hooks, monkeypatching and external callers remain
outside the proof scope. Never use this module to authorize bridge retirement.
"""
import ast
from collections import Counter
import importlib.util
import re

SIGNALS = {"unresolved-dynamic-import", "unresolved-relative-dynamic-import"}
LIMIT = 128
DEPTH = 24
UNKNOWN = object()
IMPORTLIB = object()
IMPORT_FUNCTION = object()
MODULE_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*\Z")

# Intent is human-reviewed evidence, not inferred from a test filename.
# A different source blob invalidates the intent annotation even at the same line.
REVIEWED = {
    "tests/test_remetheon_research_namespace.py": (
        "f4a57e5ab5cb39dff50e5a4404cd457a7e614512",
        {
            "canonical-test": (26,31,36,44,112,150,352,364,378,399,750,774,802,919,983,1015,1051,1085,1096,1146),
            "bridge-identity-test": (187,206,214,222,230,238,246,254,265,276,290,304,318,334,365,382,408,429,455,474,496,519,542,570,597,627,652,683,708,732,760,785,814,839,871,897,927,951,991,1024,1061,1109),
            "bridged-consumer-test": (509,510,533,555,556,557,611,616,669,670,776,805,1009,1053,1098,1101),
            "legacy-only-test": (588,),
        },
    ),
    "tests/test_remetheon_core.py": (
        "641800374d92f8bc7e42a943274265b6e03e03d8",
        {"bridge-identity-test": (32,34), "canonical-test": (33,)},
    ),
    "tests/test_pnp_external_satlib.py": (
        "a2900b3fc81fa1bee83847b229ef9af616e105db",
        {"canonical-test": (71,)},
    ),
    "remetheon/memory/kernel_composition.py": (
        "3dbc40e8e17679de4348725bd1920321d108fd40",
        {"canonical-runtime-dispatch": (386,)},
    ),
}


def reviewed_intent(path, blob, line):
    pinned = REVIEWED.get(path)
    if pinned and pinned[0] == blob:
        for label, lines in pinned[1].items():
            if line in lines:
                return label
    return "unreviewed"


def _strings(value):
    return isinstance(value, frozenset) and bool(value)


def _merge(values):
    values = list(values)
    if not values or not all(_strings(v) for v in values):
        return UNKNOWN
    combined = frozenset().union(*values)
    return combined if len(combined) <= LIMIT else UNKNOWN


def _base(node):
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _writes(node):
    """Conservative invalidations in this scope; do not descend into definitions."""
    result = set()
    pending = [node]
    while pending:
        part = pending.pop()
        if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result.add(part.name)
            continue
        if isinstance(part, ast.Lambda):
            continue
        if isinstance(part, ast.Name) and isinstance(part.ctx, (ast.Store, ast.Del)):
            result.add(part.id)
        if isinstance(part, (ast.Attribute, ast.Subscript)) and isinstance(part.ctx, (ast.Store, ast.Del)):
            result.add(_base(part))
        if isinstance(part, (ast.Import, ast.ImportFrom)):
            for alias in part.names:
                result.add(alias.asname or alias.name.split(".")[0])
        if isinstance(part, (ast.Global, ast.Nonlocal)):
            result.update(part.names)
        if isinstance(part, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            result.add(part.name)
        if isinstance(part, ast.MatchMapping):
            result.add(part.rest)
        # A method on an object may mutate it. The import call itself is not
        # treated as a write to the importlib binding.
        if isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute):
            if part.func.attr != "import_module":
                result.add(_base(part.func.value))
        pending.extend(ast.iter_child_nodes(part))
    result.discard(None)
    return result


def _suite_writes(body):
    return set().union(*(_writes(stmt) for stmt in body)) if body else set()


def _arguments(args):
    return {a.arg for a in (args.posonlyargs + args.args + args.kwonlyargs
                            + ([args.vararg] if args.vararg else [])
                            + ([args.kwarg] if args.kwarg else []))}


class Resolver:
    def __init__(self, tree):
        self.tree = tree
        self.parents = {child: parent for parent in ast.walk(tree)
                        for child in ast.iter_child_nodes(parent)}
        # A mapping is eligible only if all syntactic uses of its name are
        # loads by subscript or membership tests, with one binding in the file.
        # This excludes observed alias escape and direct mutations.
        self.safe_maps = set()
        nodes = list(ast.walk(tree))
        names = {}
        for node in nodes:
            if isinstance(node, ast.Name):
                names.setdefault(node.id, []).append(node)
        for node in nodes:
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Dict)):
                continue
            binding = node.targets[0]
            uses = names[binding.id]
            if all(use is binding or self._map_read(use) for use in uses):
                self.safe_maps.add(binding.id)
        self.globals = {}
        counts = Counter()
        for stmt in tree.body:
            counts.update(_writes(stmt))
            self._step(stmt, self.globals, set())
        for name, count in counts.items():
            if count != 1:
                self.globals[name] = UNKNOWN

    def _map_read(self, node):
        if not isinstance(node.ctx, ast.Load):
            return False
        parent = self.parents.get(node)
        if isinstance(parent, ast.Subscript) and parent.value is node:
            return isinstance(parent.ctx, ast.Load)
        return (isinstance(parent, ast.Compare) and len(parent.ops) == 1
                and isinstance(parent.ops[0], ast.In)
                and parent.comparators[0] is node)

    def _value(self, node, env, guards, depth=0):
        if depth >= DEPTH:
            return UNKNOWN
        def sub(child):
            return self._value(child, env, guards, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) is str:
            return frozenset((node.value,)) if len(node.value) <= 512 else UNKNOWN
        if isinstance(node, ast.Name):
            return env.get(node.id, UNKNOWN)
        if isinstance(node, ast.Tuple) and len(node.elts) <= LIMIT:
            # Non-string tuple fields are opaque; destructuring can still
            # extract an independent, finite string field.
            return tuple(sub(x) for x in node.elts)
        if isinstance(node, ast.Dict) and len(node.keys) <= LIMIT:
            keys = [sub(k) for k in node.keys]
            if not all(_strings(k) and len(k) == 1 for k in keys):
                return UNKNOWN
            keys = [next(iter(k)) for k in keys]
            if len(set(keys)) != len(keys):
                return UNKNOWN
            return dict(zip(keys, (sub(v) for v in node.values)))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = sub(node.left), sub(node.right)
            if not (_strings(left) and _strings(right)) or len(left) * len(right) > LIMIT:
                return UNKNOWN
            values = frozenset(a + b for a in left for b in right)
            return values if all(len(v) <= 512 for v in values) else UNKNOWN
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "zip" and "zip" not in env and not node.keywords
                and 1 <= len(node.args) <= 8):
            args = [sub(a) for a in node.args]
            if all(isinstance(a, tuple) for a in args):
                return tuple(zip(*args))
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            mapping = sub(node.value)
            if not isinstance(mapping, dict) or node.value.id not in self.safe_maps:
                return UNKNOWN
            keys = sub(node.slice)
            if (not _strings(keys) and isinstance(node.slice, ast.Name)
                    and (node.slice.id, node.value.id) in guards):
                keys = frozenset(mapping)
            if _strings(keys) and keys <= mapping.keys():
                return _merge(mapping[k] for k in keys)
        return UNKNOWN

    @staticmethod
    def _invalidate(names, env, guards):
        for name in names:
            env[name] = UNKNOWN
        guards.difference_update({pair for pair in guards if set(pair) & names})

    def _step(self, stmt, env, guards):
        value = UNKNOWN
        binding = None
        if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)):
            binding = stmt.targets[0].id
            value = self._value(stmt.value, env, guards)
            if isinstance(value, dict) and (binding not in self.safe_maps
                                            or not isinstance(stmt.value, ast.Dict)):
                value = UNKNOWN
        writes = _writes(stmt)
        self._invalidate(writes, env, guards)
        if binding is not None:
            env[binding] = value
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if alias.name == "importlib":
                    env[alias.asname or "importlib"] = IMPORTLIB
        elif isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module == "importlib":
            for alias in stmt.names:
                if alias.name == "import_module":
                    env[alias.asname or "import_module"] = IMPORT_FUNCTION
        # An unmodeled star import could shadow any current binding.
        if isinstance(stmt, ast.ImportFrom) and any(a.name == "*" for a in stmt.names):
            self._invalidate(set(env) | {"zip", "__import__"}, env, guards)

    def _bind_loop(self, target, values, env, guards, body):
        writes = _suite_writes(body)
        self._invalidate(writes, env, guards)
        def bind(t, entries):
            if isinstance(t, ast.Name):
                value = _merge(entries)
                self._invalidate({t.id}, env, guards)
                if t.id not in writes:
                    env[t.id] = value
            elif isinstance(t, ast.Tuple):
                if entries and all(isinstance(v, tuple) and len(v) == len(t.elts)
                                   for v in entries):
                    for i, field in enumerate(t.elts):
                        bind(field, [v[i] for v in entries])
                else:
                    self._invalidate(_writes(t), env, guards)
            else:
                self._invalidate(_writes(t), env, guards)
        bind(target, values if isinstance(values, tuple) else [])

    def _context(self, call):
        chain = []
        node = call
        while node in self.parents:
            parent = self.parents[node]
            chain.append((parent, node))
            node = parent
        env, guards = {}, set()
        in_function = False
        for parent, child in reversed(chain):
            if isinstance(parent, (ast.Lambda, ast.GeneratorExp, ast.DictComp, ast.SetComp,
                                   ast.AsyncFor, ast.AsyncFunctionDef, ast.While,
                                   ast.Try, ast.TryStar, ast.Match)):
                return None
            if isinstance(parent, ast.ClassDef):
                if not isinstance(child, ast.FunctionDef):
                    return None
                continue
            if isinstance(parent, ast.FunctionDef):
                if in_function or child not in parent.body:
                    return None
                in_function = True
                env = self.globals.copy()
                guards = set()
                # Names local anywhere in the function must not fall back to
                # a same-named module binding before their local assignment.
                local = _suite_writes(parent.body) | _arguments(parent.args)
                self._invalidate(local, env, guards)
            if isinstance(parent, ast.For):
                if child not in parent.body:
                    return None
                values = self._value(parent.iter, env, guards)
                # If the iterable can be reassigned in the body it is still
                # evaluated once on entry; changes to other locals are unknown.
                self._bind_loop(parent.target, values, env, guards, parent.body)
            if isinstance(parent, ast.ListComp):
                if child is not parent.elt or len(parent.generators) != 1:
                    return None
                gen = parent.generators[0]
                if gen.ifs or gen.is_async:
                    return None
                values = self._value(gen.iter, env, guards)
                self._bind_loop(gen.target, values, env, guards, [])
            if isinstance(parent, ast.With):
                if child not in parent.body:
                    return None
                for item in parent.items:
                    if item.optional_vars:
                        self._invalidate(_writes(item.optional_vars), env, guards)
            if isinstance(parent, ast.If) and child in parent.body:
                test = parent.test
                if (isinstance(test, ast.Compare) and len(test.ops) == 1
                        and isinstance(test.ops[0], ast.In)
                        and isinstance(test.left, ast.Name)
                        and isinstance(test.comparators[0], ast.Name)):
                    guards.add((test.left.id, test.comparators[0].id))
            # Only statements preceding the containing statement in the same
            # suite contribute. Branch joins invalidate rather than guess.
            for attr in ("body", "orelse"):
                suite = getattr(parent, attr, None)
                if isinstance(suite, list) and child in suite:
                    for stmt in suite[:suite.index(child)]:
                        self._step(stmt, env, guards)
                    break
        stmt = call
        while stmt in self.parents and not isinstance(stmt, ast.stmt):
            stmt = self.parents[stmt]
        if any(isinstance(n, ast.NamedExpr) for n in ast.walk(stmt)):
            return None
        return env, guards

    def resolve(self, call):
        context = self._context(call)
        if context is None or not call.args or len(call.args) > 2:
            return None
        env, guards = context
        f = call.func
        is_importlib = (
            isinstance(f, ast.Attribute) and f.attr == "import_module"
            and isinstance(f.value, ast.Name) and env.get(f.value.id) is IMPORTLIB
        ) or (isinstance(f, ast.Name) and env.get(f.id) is IMPORT_FUNCTION)
        is_builtin = isinstance(f, ast.Name) and f.id == "__import__" and f.id not in env
        if not (is_importlib or is_builtin):
            return None
        if is_builtin and (len(call.args) != 1 or call.keywords):
            return None
        if any(k.arg != "package" for k in call.keywords) or len(call.keywords) > 1:
            return None
        if len(call.args) == 2 and call.keywords:
            return None
        names = self._value(call.args[0], env, guards)
        if not _strings(names):
            return None
        package = (call.args[1] if len(call.args) == 2 else
                   call.keywords[0].value if call.keywords else None)
        targets = set()
        for name in names:
            if name.startswith("."):
                packages = self._value(package, env, guards)
                if not is_importlib or not _strings(packages) or len(names) * len(packages) > LIMIT:
                    return None
                for p in packages:
                    if not MODULE_NAME.fullmatch(p):
                        return None
                    try:
                        targets.add(importlib.util.resolve_name(name, p))
                    except (ImportError, ValueError):
                        return None
            else:
                targets.add(name)
        if not targets or len(targets) > LIMIT or not all(MODULE_NAME.fullmatch(t) for t in targets):
            return None
        return sorted(targets)


def _signal(node):
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    name = (func.id if isinstance(func, ast.Name) else
            func.attr if isinstance(func, ast.Attribute) else "")
    if name not in ("import_module", "__import__"):
        return None
    if (not node.args or not isinstance(node.args[0], ast.Constant)
            or not isinstance(node.args[0].value, str)):
        return "unresolved-dynamic-import"
    if node.args[0].value.startswith("."):
        return "unresolved-relative-dynamic-import"
    return None


def classify(tree, raw_rows, path, source_blob, tracked_paths):
    """One additive result per raw signal; never remove a raw finding."""
    keys = sorted({(line, kind) for line, kind, _ in raw_rows if kind in SIGNALS})
    if not keys:
        return []
    resolver = Resolver(tree)
    sites = {}
    for node in ast.walk(tree):
        kind = _signal(node)
        if kind:
            sites.setdefault((node.lineno, kind), []).append(node)
    results = []
    for line, kind in keys:
        calls = sites.get((line, kind), [])
        values = [resolver.resolve(call) for call in calls]
        bounded = bool(values) and all(v is not None for v in values)
        targets = sorted({v for value in values if value for v in value}) if bounded else []
        if len(targets) > LIMIT:
            bounded, targets = False, []
        tracked = {t: (t.replace(".", "/") + ".py" in tracked_paths
                       or t.replace(".", "/") + "/__init__.py" in tracked_paths)
                   for t in targets}
        results.append({
            "path": path, "line": line, "kind": kind, "source_blob": source_blob,
            "status": "source-candidates" if bounded else "unknown",
            "targets": targets, "tracked_targets": tracked,
            "call_count": len(calls),
            "reviewed_intent": (reviewed_intent(path, source_blob, line)
                                if bounded else "unreviewed"),
            "reason": ("bounded source expression; not runtime certification" if bounded
                       else "unsupported, ambiguous or over-limit source expression"),
        })
    return results
