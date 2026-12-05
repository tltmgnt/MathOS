"""Typed symbolic abstraction and operation congruence conjectures.

A small reviewed signature catalog suggests hole types, not kernel type
judgments. Only independent exact proof and replay may establish a result.
"""
from remetheon.memory.theorem_memory import INIT_PROFILE, _append, _contract
from remetheon.memory.theorem_schema import generalize_pair
from remetheon.proof_analysis.research_cost import charge_work

# Only monomorphic, explicitly applied operations in the trusted IR catalog.
OPERATIONS = {
    "Nat.succ": ("Nat", 1),
    "Nat.add": ("Nat", 2),
    "Nat.mul": ("Nat", 2),
    "Int.add": ("Int", 2),
    "Int.mul": ("Int", 2),
}
_ATOMS = {"Nat.zero": "Nat", "Bool.true": "Bool", "Bool.false": "Bool",
          "True": "Prop", "False": "Prop"}
_NAT = {"nodes": [{"op": "const", "name": "Nat"}], "root": 0}


def _type_hint(graph):
    """Conservative bottom-up hints for closed monomorphic syntax."""
    nodes, types = graph["nodes"], []
    for n in nodes:
        charge_work(1)
        op = n["op"]
        hint = None
        if op == "nat":
            hint = "Nat"
        elif op == "const":
            hint = _ATOMS.get(n["name"])
        elif op == "app":
            fn = nodes[n["fn"]]
            sig = OPERATIONS.get(fn.get("name")) if fn["op"] == "const" else None
            if sig and len(n["args"]) == sig[1] and all(types[a] == sig[0] for a in n["args"]):
                hint = sig[0]
            elif (fn == {"op": "const", "name": "Nat.lt"}
                  and len(n["args"]) == 2 and all(types[a] == "Nat" for a in n["args"])):
                hint = "Prop"
        elif op == "eq":
            a, b = types[n["left"]], types[n["right"]]
            if a is not None and a == b:
                hint = "Prop"
        elif op in ("and", "or", "arrow", "iff"):
            if types[n["left"]] == types[n["right"]] == "Prop":
                hint = "Prop"
        elif op == "not" and types[n["arg"]] == "Prop":
            hint = "Prop"
        elif op == "ascribe":
            domain = nodes[n["right"]]
            name = (domain.get("name") if domain["op"] == "const"
                    else "Prop" if domain["op"] == "prop" else None)
            if name in ("Nat", "Int", "Bool", "Prop") and types[n["left"]] == name:
                hint = name
        types.append(hint)
    return types[graph["root"]]


def symbolic_conjecture(a, b, *, profile=INIT_PROFILE):
    """Generalize repeated disagreements with independently suggested sorts.

    The existing anti-unifier constructs the shared skeleton. Its temporary
    Nat hole domains are replaced only after both examples agree on a
    recognized sort. Unknown or incompatible sorts decline. A bare
    proposition hole is uninformative and is not enqueued.
    """
    charge_work(len(a["nodes"]) + len(b["nodes"]))
    proposal = generalize_pair(a, b, _NAT, profile=profile)
    left, right = proposal["instances"]
    if not left:
        return None
    types = []
    for x, y in zip(left, right):
        tx, ty = _type_hint(x), _type_hint(y)
        if tx is None or tx != ty:
            return None
        types.append(tx)
    graph = proposal["graph"]
    nodes = list(graph["nodes"])
    root = graph["root"]
    binders = []
    for hint in types:
        n = nodes[root]
        if n["op"] != "forall":
            raise ValueError("unexpected anti-unifier telescope")
        binders.append((n["binder"], hint))
        root = n["body"]
    if nodes[root]["op"] == "var":
        return None
    # Preserve the original canonical graph for the numeric-only case.
    if all(hint == "Nat" for hint in types):
        return graph
    domains = {}
    for _, hint in binders:
        if hint not in domains:
            domains[hint] = len(nodes)
            nodes.append({"op": "prop"} if hint == "Prop" else
                         {"op": "const", "name": hint})
    for binder, hint in reversed(binders):
        charge_work(1)
        nodes.append({"op": "forall", "binder": binder,
                      "domain": domains[hint], "body": root})
        root = len(nodes)-1
    from remetheon.memory.proof_discovery import subgraph
    result = subgraph({"nodes": nodes, "root": root}, root)
    _contract(profile, result)
    return result


def operation_invariants(graph, *, profile=INIT_PROFILE):
    """Propose equality-preservation in each argument of recognized operations.

    This is congruence, not an inferred algebraic identity or induction.
    Recognition requires a reachable saturated explicit application.
    """
    from remetheon.memory.proof_discovery import subgraph
    _contract(profile, graph)
    charge_work(len(graph["nodes"]))
    reachable = subgraph(graph, graph["root"])["nodes"]
    names = set()
    for n in reachable:
        charge_work(1)
        if n["op"] == "app":
            fn = reachable[n["fn"]]
            name = fn.get("name") if fn["op"] == "const" else None
            if name in OPERATIONS and len(n["args"]) == OPERATIONS[name][1]:
                names.add(name)
    for name in sorted(names):
        domain, arity = OPERATIONS[name]
        for pos in range(arity):
            charge_work(1)
            nodes = [{"op": "const", "name": domain},
                     {"op": "const", "name": name}]
            # x, y and unchanged arguments are explicit quantified variables.
            for binder in range(arity+1):
                nodes.append({"op": "var", "binder": binder})
            left, right = [], []
            other = 4
            for i in range(arity):
                if i == pos:
                    left.append(2)
                    right.append(3)
                else:
                    left.append(other)
                    right.append(other)
                    other += 1
            nodes.append({"op": "eq", "left": 2, "right": 3})
            premise = len(nodes)-1
            nodes.append({"op": "app", "fn": 1, "args": left})
            l = len(nodes)-1
            nodes.append({"op": "app", "fn": 1, "args": right})
            r = len(nodes)-1
            nodes.append({"op": "eq", "left": l, "right": r})
            nodes.append({"op": "arrow", "left": premise, "right": len(nodes)-1})
            root = len(nodes)-1
            for binder in reversed(range(arity+1)):
                nodes.append({"op": "forall", "binder": binder, "domain": 0, "body": root})
                root = len(nodes)-1
            result = {"nodes": nodes, "root": root}
            _contract(profile, result)
            yield result, {"kind": "operation_congruence", "operation": name, "argument": pos}
