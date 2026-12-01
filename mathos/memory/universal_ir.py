"""Flat, data-only mathematical expressions and a Lean-checked goal contract.

The graph syntax represents terms, dependent binders and propositions; Lean
is the type authority. No Python-side inference of mathematical equivalence.
The current trusted backend is pinned Lean Init, not arbitrary Lean source.
"""
import hashlib
import json
import re

# This is a trusted environment policy, not an input-size restriction.
INIT_CONSTANTS = frozenset({
    "Nat", "Int", "Bool", "List", "Option", "Prod", "Sum", "Fin",
    "True", "False", "Eq", "And", "Or", "Not", "Iff", "Exists",
    "Nat.zero", "Nat.succ", "Nat.add", "Nat.mul", "Nat.le", "Nat.lt", "LE.le",
    "Nat.add_zero", "Nat.zero_add",
    "Int.add", "Int.mul", "Bool.true", "Bool.false", "List.nil", "List.cons",
    "Eq.refl", "Eq.trans", "congrArg", "Sigma", "Sigma.mk", "Subtype", "Subtype.mk",
    "Prod.mk", "Fin.mk", "Nat.zero_lt_succ", "True.intro", "And.intro", "And.left", "And.right",
    "Or.inl", "Or.inr", "Or.elim", "False.elim", "Iff.intro", "Exists.intro", "id",
})
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
_FIELDS = {
    "prop": (), "type": ("level",), "nat": ("value",),
    "const": ("name",), "var": ("binder",),
    "app": ("fn", "args"),
    "forall": ("binder", "domain", "body"),
    "exists": ("binder", "domain", "body"),
    "lambda": ("binder", "domain", "body"),
    "arrow": ("left", "right"), "eq": ("left", "right"),
    "and": ("left", "right"), "or": ("left", "right"),
    "iff": ("left", "right"), "ascribe": ("left", "right"), "not": ("arg",),
}
_BINARY = {"arrow": "→", "eq": "=", "and": "∧", "or": "∨", "iff": "↔", "ascribe": ":"}


def _natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer")
    return value


def _name(value, allowed):
    if (type(value) is not str or not _NAME.fullmatch(value)
            or value not in allowed):
        raise ValueError("constant is outside the trusted environment")
    # Fully qualified, quoted identifiers cannot inject notation or commands.
    return "_root_." + ".".join("«" + part + "»" for part in value.split("."))


def render(graph, *, allowed_constants=INIT_CONSTANTS):
    """Validate a finite topologically ordered expression DAG and render Lean.

    References must point backward. Binder identifiers are integers local to
    the expression; closure is checked, with no auto-implicit declarations.
    There is no fixed node, binder or depth limit in the graph format.
    """
    if type(graph) is not dict or set(graph) != {"nodes", "root"}:
        raise ValueError("invalid expression graph")
    nodes = graph["nodes"]
    root = _natural(graph["root"])
    if type(nodes) is not list or root >= len(nodes):
        raise ValueError("invalid root")
    rendered, free = [], []
    for i, node in enumerate(nodes):
        if type(node) is not dict or type(node.get("op")) is not str:
            raise ValueError("invalid expression node")
        op = node["op"]
        if op not in _FIELDS or set(node) != {"op", *_FIELDS[op]}:
            raise ValueError("invalid node fields")

        def ref(j):
            if type(j) is not int or not 0 <= j < i:
                raise ValueError("forward, cyclic or invalid node reference")
            return rendered[j], free[j]

        names = set()
        if op == "prop":
            term = "Prop"
        elif op == "type":
            term = "(Type " + str(_natural(node["level"])) + ")"
        elif op == "nat":
            term = "(" + str(_natural(node["value"])) + " : Nat)"
        elif op == "const":
            term = _name(node["name"], allowed_constants)
        elif op == "var":
            b = _natural(node["binder"])
            term, names = "v" + str(b), {b}
        elif op == "app":
            fn, names = ref(node["fn"])
            names = set(names)
            args = node["args"]
            if type(args) is not list or not args:
                raise ValueError("application requires arguments")
            parts = [fn]
            for j in args:
                arg, f = ref(j)
                parts.append(arg)
                names.update(f)
            term = "(" + " ".join(parts) + ")"
        elif op in ("forall", "exists", "lambda"):
            b = _natural(node["binder"])
            domain, df = ref(node["domain"])
            body, bf = ref(node["body"])
            names = df | (bf - {b})
            prefix = {"forall": "∀", "exists": "∃", "lambda": "fun"}[op]
            separator = " => " if op == "lambda" else ", "
            term = "(" + prefix + " (v" + str(b) + " : " + domain + ")" + separator + body + ")"
        elif op in _BINARY:
            left, lf = ref(node["left"])
            right, rf = ref(node["right"])
            names = lf | rf
            term = "(" + left + " " + _BINARY[op] + " " + right + ")"
        else:
            arg, names = ref(node["arg"])
            term = "(¬ " + arg + ")"
        rendered.append(term)
        free.append(set(names))
    if free[root]:
        raise ValueError("unbound variables in root expression")
    return rendered[root]


def obligation(graph, *, allowed_constants=INIT_CONSTANTS):
    """Identity binds exact graph and rendered goal, not semantic equivalence."""
    goal = render(graph, allowed_constants=allowed_constants)
    canonical = json.dumps(graph, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload = "mathos-umir/init-v1\n" + canonical + "\n" + goal
    return {"id": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            "profile": "lean-init-4.14.0", "goal": goal}
