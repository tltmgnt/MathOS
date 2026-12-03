"""Structural abstraction and quantified theorem specialization.

Matching proposes applications, never mathematical facts. Lean checks the
exact goal, types and all dependencies before a result enters theorem memory.
"""
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _append, _contract,
)

_BIND = {"forall", "exists", "lambda"}
_REFS = ("left", "right", "arg", "fn", "domain", "body")


def _children(node):
    return [node[k] for k in _REFS if k in node] + node.get("args", [])


def _shape(node):
    return {k: v for k, v in node.items() if k not in (*_REFS, "args", "binder")}


def _local(binder, scope):
    for depth, b in enumerate(reversed(scope)):
        if b == binder:
            return depth
    return None


def _match(pattern, start, target, *, metas=(), profile=INIT_PROFILE):
    """First-order structural matching with alpha-aware nested binders.

    Outer parameters can match closed expressions only. Under a nested
    binder, a match that depends on that binder is intentionally rejected.
    """
    p, t = pattern["nodes"], target["nodes"]
    bindings, seen = {}, set()
    pending = [(start, target["root"], (), ())]
    while pending:
        i, j, ps, ts = pending.pop()
        state = (i, j, ps, ts)
        if state in seen:
            continue
        seen.add(state)
        a, b = p[i], t[j]
        if a["op"] == "var":
            local = _local(a["binder"], ps)
            if local is None and a["binder"] in metas:
                arg = subgraph(target, j)
                try:
                    _contract(profile, arg)
                except ValueError:
                    return None
                old = bindings.get(a["binder"])
                if old is not None and not alpha_equal(old, arg, profile=profile):
                    return None
                bindings[a["binder"]] = arg
                continue
            if b["op"] != "var" or local is None or local != _local(b["binder"], ts):
                return None
            continue
        if _shape(a) != _shape(b):
            return None
        if a["op"] in _BIND:
            pending.append((a["domain"], b["domain"], ps, ts))
            pending.append((a["body"], b["body"], ps + (a["binder"],), ts + (b["binder"],)))
        else:
            ac, bc = _children(a), _children(b)
            if len(ac) != len(bc):
                return None
            pending.extend((x, y, ps, ts) for x, y in zip(ac, bc))
    return bindings


def alpha_equal(a, b, *, profile=INIT_PROFILE):
    """Syntactic alpha-equivalence of closed graphs, not definitional equality."""
    _contract(profile, a)
    _contract(profile, b)
    return _match(a, a["root"], b, profile=profile) is not None


def match_schema(schema, target, *, profile=INIT_PROFILE):
    """Infer closed arguments for a full or partial leading forall telescope."""
    _contract(profile, schema)
    _contract(profile, target)
    nodes, root = schema["nodes"], schema["root"]
    params, prefixes = [], []
    while nodes[root]["op"] == "forall":
        binder = nodes[root]["binder"]
        if binder in params:
            break
        params.append(binder)
        root = nodes[root]["body"]
        prefixes.append((tuple(params), root))
    # A partial specialization may itself be universally quantified.
    for parameters, body in reversed(prefixes):
        matches = _match(schema, body, target, metas=parameters, profile=profile)
        if matches is not None and all(p in matches for p in parameters):
            return [matches[p] for p in parameters]
    return None


def specialize_matching(memory, target, *, profile=INIT_PROFILE):
    """Try indexed schema candidates; admit only kernel-checked applications."""
    for rid in memory.schema_candidates(profile=profile):
        try:
            record = memory._load(rid)
            args = match_schema(record["graph"], target, profile=profile)
            if args is None:
                continue
            proof = memory.specialize(target, rid, args, profile=profile)
            return {"status": "proved", "proof": proof, "schema": rid}
        except ReplayFailure as exc:
            if exc.report.get("status") in ("deferred", "unavailable"):
                return {"status": "deferred"}
        except ValueError:
            continue
    return {"status": "unresolved"}


def generalize_pair(a, b, domain, *, profile=INIT_PROFILE):
    """Anti-unify two binder-free closed expressions with a proposed hole type.

    Repeated disagreement pairs share a quantified parameter. The supplied
    domain is a hypothesis about the hole type, not a type inference result.
    The result is only a conjecture, even if both inputs were theorems.
    """
    for graph in (a, b, domain):
        _contract(profile, graph)
    aa, bb = a["nodes"], b["nodes"]
    for graph in (a, b):
        if any(n["op"] in _BIND or n["op"] == "var"
               for n in subgraph(graph, graph["root"])["nodes"]):
            raise ValueError("anti-unification currently requires binder-free input")
    nodes, memo, holes = [], {}, []
    stack = [(a["root"], b["root"], False)]
    while stack:
        i, j, done = stack.pop()
        pair = (i, j)
        if pair in memo:
            continue
        x, y = aa[i], bb[j]
        xc, yc = _children(x), _children(y)
        if _shape(x) != _shape(y) or len(xc) != len(yc):
            # Coalesce structurally identical disagreements even when the
            # input DAG represents equal subterms with different indices.
            left, right = subgraph(a, i), subgraph(b, j)
            for k, (old_l, old_r) in enumerate(holes):
                if alpha_equal(left, old_l, profile=profile) and alpha_equal(right, old_r, profile=profile):
                    break
            else:
                k = len(holes)
                holes.append((left, right))
            memo[pair] = len(nodes)
            nodes.append({"op": "var", "binder": k})
        elif not done:
            stack.append((i, j, True))
            stack.extend((u, v, False) for u, v in zip(xc, yc))
        else:
            node = dict(x)
            for key in _REFS:
                if key in x:
                    node[key] = memo[(x[key], y[key])]
            if "args" in x:
                node["args"] = [memo[(u, v)] for u, v in zip(x["args"], y["args"])]
            memo[pair] = len(nodes)
            nodes.append(node)
    root = memo[(a["root"], b["root"])]
    if holes:
        d = _append(nodes, domain)
        for k in reversed(range(len(holes))):
            nodes.append({"op": "forall", "binder": k, "domain": d, "body": root})
            root = len(nodes)-1
    conjecture = {"nodes": nodes, "root": root}
    _contract(profile, conjecture)
    return {"status": "conjecture", "graph": conjecture,
            "instances": [[p[0] for p in holes], [p[1] for p in holes]]}


def reflexive_schema_term(graph):
    """Propose an explicit lambda proof for a quantified reflexive equality."""
    nodes, root = [], graph["root"]
    binders = []
    while graph["nodes"][root]["op"] == "forall":
        n = graph["nodes"][root]
        binders.append(n)
        root = n["body"]
    n = graph["nodes"][root]
    if n["op"] != "eq":
        return None
    # Retain original indices and wrap the open left-hand term in its
    # original telescope. Lean decides if the right-hand term is equal.
    _append(nodes, graph)
    fn = len(nodes)
    nodes.append({"op": "const", "name": "Eq.refl"})
    nodes.append({"op": "app", "fn": fn, "args": [n["left"]]})
    for b in reversed(binders):
        nodes.append({"op": "lambda", "binder": b["binder"],
                      "domain": b["domain"], "body": len(nodes)-1})
    return {"nodes": nodes, "root": len(nodes)-1}


def verify_generalization(memory, candidate, *, proof_term=None,
                          strategy=None, profile=INIT_PROFILE):
    """A generalized conjecture must receive its own fresh proof."""
    if proof_term is None and strategy is None:
        proof_term = reflexive_schema_term(candidate["graph"])
        if proof_term is None:
            strategy = "intro_reflexivity"
    recipe = ({"kind": "term", "term": proof_term} if proof_term is not None
              else {"kind": "strategy", "strategy": strategy})
    try:
        rid = memory.admit(candidate["graph"], recipe, profile=profile)
    except ReplayFailure as exc:
        return {"status": ("deferred" if exc.report.get("status") in ("deferred", "unavailable")
                           else "unresolved")}
    return {"status": "proved", "proof": rid}
