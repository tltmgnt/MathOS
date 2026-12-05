"""Finite contextual forward search and provenance-preserving theorem reuse.

The combinator is a closed theorem taking selected record propositions as
explicit premises. Existing theorem-memory composition supplies their proofs.
No assumed proposition is admitted as a fact.
"""
from remetheon.memory.contextual_discovery import ContextualDiscovery
from remetheon.memory.proof_discovery import subgraph
from remetheon.memory.theorem_memory import ReplayFailure, _append, _contract, _id
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


def _forward_model(context, budget, extra_graphs=()):
    """Shared finite syntactic inference model; extra graphs are not seeds."""
    limits = budget.limits
    profile = context.profile
    hypotheses = list(context._hypotheses)
    goal = context._conclusion
    while goal["nodes"][goal["root"]]["op"] == "arrow":
        budget.tick(len(goal["nodes"]))
        top = goal["nodes"][goal["root"]]
        hypotheses.append(subgraph(goal, top["left"]))
        goal = subgraph(goal, top["right"])

    formulas, pending, rules = {}, [], set()
    edges = 0

    def intern(graph):
        budget.tick(len(graph["nodes"]))
        name = _contract(profile, graph)["goal"]
        if name not in formulas:
            if len(formulas) >= limits.max_nodes:
                raise ResourceLimitError("context formula limit exceeded")
            formulas[name] = graph
            pending.append(name)
        return name

    def route(name, op, *args):
        nonlocal edges
        budget.tick(1 + len(args))
        item = (name, op, args)
        if item not in rules:
            edges += 1 + len(args)
            if edges > limits.max_edges:
                raise ResourceLimitError("context rule limit exceeded")
            rules.add(item)

    target = intern(goal)
    local = [intern(h) for h in hypotheses]
    record_keys = [intern(g) for g in extra_graphs]
    seeds = set()
    while pending:
        name = pending.pop()
        graph = formulas[name]
        budget.tick(len(graph["nodes"]))
        top = graph["nodes"][graph["root"]]
        if top == {"op": "const", "name": "True"}:
            seeds.add(name)
        if top["op"] not in ("and", "or", "arrow"):
            continue
        a, b = (intern(subgraph(graph, top[k])) for k in ("left", "right"))
        if top["op"] == "and":
            route(name, "And.intro", a, b)
            route(a, "And.left", name)
            route(b, "And.right", name)
        elif top["op"] == "or":
            route(name, "Or.inl", a)
            route(name, "Or.inr", b)
        else:
            route(b, "apply", name, a)

    return formulas, rules, target, local, seeds, hypotheses, record_keys


def forward_term(context, *, limits=None):
    """Find a proof term in a finite closed propositional fragment.

    Peel leading nondependent arrows in the conclusion, then saturate
    subformulas by True, conjunction introduction/projection, disjunction
    introduction and implication application. Each fact gets a witness
    only after its premises do. Incomplete search; no negative theorem.
    """
    return _forward_term(context, Budget(Limits() if limits is None else limits))


def _forward_term(context, budget, *, split_used=None):
    """When split_used is supplied, return (target term, derived major).

    A major is a closed proof of a reachable disjunction with neither
    disjunct already known. The usual forward-only result is unchanged.
    """
    limits = budget.limits
    profile = context.profile
    formulas, rules, target, local, seeds, hypotheses, _ = _forward_model(context, budget)

    nodes, facts, domains = [], {}, []

    def emit(node):
        budget.tick()
        if len(nodes) >= limits.max_nodes:
            raise ResourceLimitError("context term node limit exceeded")
        nodes.append(node)
        return len(nodes) - 1

    def copy(graph):
        budget.tick(len(graph["nodes"]))
        if len(nodes) + len(graph["nodes"]) > limits.max_nodes:
            raise ResourceLimitError("context term node limit exceeded")
        return _append(nodes, graph)

    def fact(name, term):
        facts[name] = emit({"op": "ascribe", "left": term,
                            "right": copy(formulas[name])})

    for binder, (name, graph) in enumerate(zip(local, hypotheses)):
        domains.append(copy(graph))
        if name not in facts:
            fact(name, emit({"op": "var", "binder": binder}))
    for name in sorted(seeds):
        if name not in facts:
            fact(name, emit({"op": "const", "name": "True.intro"}))

    rules = sorted(rules)
    while target not in facts:
        changed = False
        for name, op, args in rules:
            budget.tick(1 + len(args))
            if name in facts or any(a not in facts for a in args):
                continue
            terms = [facts[a] for a in args]
            if op == "apply":
                fn, terms = terms[0], terms[1:]
            else:
                fn = emit({"op": "const", "name": op})
            fact(name, emit({"op": "app", "fn": fn, "args": terms}))
            changed = True
            if name == target:
                break
        if not changed:
            break

    def close(name):
        root = facts[name]
        for binder in reversed(range(len(domains))):
            root = emit({"op": "lambda", "binder": binder,
                         "domain": domains[binder], "body": root})
        term = {"nodes": nodes, "root": root}
        _contract(profile, term)
        return term

    if target in facts:
        term = close(target)
        return (term, None) if split_used is not None else term
    if split_used is None:
        return None
    explicit = set(local)
    for name in sorted(facts):
        budget.tick()
        if name in split_used or name in explicit:
            continue
        graph = formulas[name]
        top = graph["nodes"][graph["root"]]
        if top["op"] != "or":
            continue
        budget.tick(len(graph["nodes"]))
        a, b = (subgraph(graph, top[k]) for k in ("left", "right"))
        budget.tick(len(a["nodes"]) + len(b["nodes"]))
        if any(_contract(profile, g)["goal"] in facts for g in (a, b)):
            continue
        return None, (name, graph, close(name))
    return None, None


def prove_with_records(context, records, *, limits=None, max_replays=1000, case_analysis=False,
                       inferred_cases=False):
    """Kernel-check a local combinator and compose with selected record proofs.

    Optional case_analysis permits scoped splitting of explicit disjunctions;
    inferred_cases additionally allows forward-derived disjunctions.
    Every selected record is a conservative dependency, even if unused.
    No proof term from memory is inlined into an independent term recipe.
    Selection and replay limits count top-level inputs, not all transitive
    kernel work. A valid combinator may remain if final composition fails.
    """
    if not isinstance(context, ContextualDiscovery):
        raise ValueError("expected ContextualDiscovery")
    if type(case_analysis) is not bool or type(inferred_cases) is not bool:
        raise ValueError("case options must be boolean")
    if inferred_cases and not case_analysis:
        raise ValueError("inferred_cases requires case_analysis")
    if type(records) is not list:
        raise ValueError("records must be a list")
    if type(max_replays) is not int or max_replays < 1:
        raise ValueError("max_replays must be positive")
    limits = Limits() if limits is None else limits
    budget = Budget(limits)
    report = {"goal": context.goal_id, "conclusion": context.target_id,
              "scope": "conditional" if context._hypotheses else "unconditional"}
    mem, profile = context.memory, context.profile
    try:
        for rid in records:
            budget.tick()
            _id(rid)
        ids = list(dict.fromkeys(records))
        if len(ids) > max_replays:
            raise ResourceLimitError("context record replay limit exceeded")
        premises = []
        for rid in ids:
            budget.tick()
            item = mem.replay(rid)
            record = item["record"]
            if record["profile"] != profile:
                raise ValueError("cross-profile contextual reuse")
            claim = _contract(profile, record["graph"])
            if (item["id"] != rid or item["term"] is None
                    or item["evidence"].get("status") != "kernel_checked"
                    or any(item["evidence"].get(k) != v for k, v in claim.items())):
                raise ValueError("exact exportable contextual dependency required")
            premises.append(record["graph"])
        combined = ContextualDiscovery(mem, premises + context._hypotheses,
                                       context._conclusion, profile=profile)
        if case_analysis:
            from remetheon.memory.contextual_cases import case_term
            term = case_term(combined, budget=budget, inferred=inferred_cases)
        else:
            term = forward_term(combined, limits=limits)
        if term is None:
            return {**report, "status": "unresolved"}
        combinator = mem.admit(combined.conditional_graph, {"kind": "term", "term": term},
                               profile=profile)
        proof = (mem.compose(context.conditional_graph, combinator, ids, profile=profile)
                 if ids else combinator)
        context._checked(proof, context._conditional)
    except ResourceLimitError:
        return {**report, "status": "deferred", "reason": "resource_limit"}
    except ReplayFailure as exc:
        return {**report, "status": ("deferred" if exc.report.get("status") in
                 ("deferred", "unavailable") else "candidate_rejected")}
    except ValueError:
        return {**report, "status": "deferred", "reason": "unusable_record_or_candidate"}
    return {**report, "status": "kernel_checked", "proof": proof,
            "combinator": combinator, "selected_records": ids}
