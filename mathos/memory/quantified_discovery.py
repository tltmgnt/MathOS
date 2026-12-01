"""Bounded forward proof synthesis under an explicit universal telescope.

Search is syntactic and incomplete. Open hypotheses are local terms only.
No specialization, induction, arbitrary tactics or type inference. Lean
checks the complete lambda against the original quantified proposition.
"""
from mathos.memory.theorem_memory import INIT_PROFILE, ReplayFailure, _contract
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def quantified_term(graph, *, profile=INIT_PROFILE, limits=None):
    budget = Budget(Limits() if limits is None else limits)
    source = graph["nodes"]
    if len(source) > budget.limits.max_nodes:
        raise ResourceLimitError("quantified source node limit exceeded")
    budget.tick(len(source))
    _contract(profile, graph)
    root = graph["root"]
    telescope = []
    bound = set()
    while source[root]["op"] == "forall":
        budget.tick()
        node = source[root]
        binder = node["binder"]
        # A repeated leading binder shadows earlier local expressions.
        # Decline rather than conflate distinct scopes.
        if binder in bound:
            return None
        bound.add(binder)
        telescope.append((binder, node["domain"]))
        root = node["body"]
    if not telescope:
        return None
    # Retain original indices for scoped type ascriptions. Use fresh
    # identifiers for proof binders, including those in nested opaque terms.
    nodes = list(source)
    fresh = 1 + max(n.get("binder", -1) for n in source)
    assumptions = []
    while source[root]["op"] == "arrow":
        budget.tick()
        node = source[root]
        assumptions.append((fresh, node["left"]))
        fresh += 1
        root = node["right"]

    # Intern structural identities without expanding shared DAGs into trees.
    # Nested binders are opaque; no alpha conversion or binder opening.
    intern, keys, representatives = {}, [], {}
    edges = 0
    for i, node in enumerate(source):
        fields = []
        for k, v in sorted(node.items()):
            budget.tick()
            if k in ("left", "right", "arg", "fn", "domain", "body"):
                v = keys[v]
                edges += 1
            elif k == "args":
                budget.tick(len(v))
                edges += len(v)
                v = tuple(keys[j] for j in v)
            fields.append((k, v))
        if edges > budget.limits.max_edges:
            raise ResourceLimitError("quantified source edge limit exceeded")
        signature = tuple(fields)
        key = intern.setdefault(signature, len(intern))
        keys.append(key)
        representatives.setdefault(key, i)

    def emit(node):
        budget.tick()
        if len(nodes) >= budget.limits.max_nodes:
            raise ResourceLimitError("quantified term node limit exceeded")
        nodes.append(node)
        return len(nodes) - 1

    facts, rules, visited = {}, set(), set()
    pending = [root, *(i for _, i in assumptions)]

    def fact(key, term):
        facts[key] = emit({"op": "ascribe", "left": term,
                           "right": representatives[key]})

    def route(key, op, *args):
        nonlocal edges
        budget.tick(1 + len(args))
        rule = (key, op, args)
        if rule not in rules:
            edges += 1 + len(args)
            if edges > budget.limits.max_edges:
                raise ResourceLimitError("quantified rule edge limit exceeded")
            rules.add(rule)

    for binder, domain in assumptions:
        key = keys[domain]
        if key not in facts:
            fact(key, emit({"op": "var", "binder": binder}))

    while pending:
        budget.tick()
        i = pending.pop()
        key, node = keys[i], source[i]
        if key in visited:
            continue
        visited.add(key)
        op = node["op"]
        if node == {"op": "const", "name": "True"} and key not in facts:
            fact(key, emit({"op": "const", "name": "True.intro"}))
        elif op == "eq" and keys[node["left"]] == keys[node["right"]] and key not in facts:
            fn = emit({"op": "const", "name": "Eq.refl"})
            fact(key, emit({"op": "app", "fn": fn, "args": [node["left"]]}))
        elif op in ("and", "or", "arrow"):
            x, y = node["left"], node["right"]
            a, b = keys[x], keys[y]
            pending.extend((x, y))
            if op == "and":
                route(key, "And.intro", a, b)
                route(a, "And.left", key)
                route(b, "And.right", key)
            elif op == "or":
                route(key, "Or.inl", a)
                route(key, "Or.inr", b)
            else:
                route(b, "apply", key, a)

    target = keys[root]
    ordered = sorted(rules)
    while target not in facts:
        changed = False
        for key, op, args in ordered:
            budget.tick(1 + len(args))
            if key in facts or any(a not in facts for a in args):
                continue
            terms = [facts[a] for a in args]
            if op == "apply":
                fn, terms = terms[0], terms[1:]
            else:
                fn = emit({"op": "const", "name": op})
            fact(key, emit({"op": "app", "fn": fn, "args": terms}))
            changed = True
            if target in facts:
                break
        if not changed:
            return None
    proof = facts[target]
    for binder, domain in reversed(telescope + assumptions):
        proof = emit({"op": "lambda", "binder": binder, "domain": domain, "body": proof})
    term = {"nodes": nodes, "root": proof}
    _contract(profile, term)
    return term


def prove_quantified(memory, graph, *, profile=INIT_PROFILE, limits=None):
    """Admit and replay only the exact closed quantified goal.

    A failed search is not refutation; a failed replay is not evidence.
    Limits bound instrumented search, not rendering or transitive kernel work.
    """
    try:
        term = quantified_term(graph, profile=profile, limits=limits)
        if term is None:
            return {"status": "unresolved"}
        claim = _contract(profile, graph)
        rid = memory.admit(graph, {"kind": "term", "term": term}, profile=profile)
        item = memory.replay(rid)
        if (item["record"]["profile"] != profile or item["term"] is None
                or item["evidence"].get("status") != "kernel_checked"
                or any(item["evidence"].get(k) != v for k, v in claim.items())):
            raise ValueError("quantified proof replay mismatch")
    except ResourceLimitError:
        return {"status": "deferred", "reason": "resource_limit"}
    except ReplayFailure as exc:
        return {"status": "deferred" if exc.report.get("status") in ("deferred", "unavailable")
                else "candidate_rejected"}
    except ValueError:
        return {"status": "deferred", "reason": "invalid_goal_or_replay"}
    return {"status": "kernel_checked", "goal": claim["id"], "proof": rid}
