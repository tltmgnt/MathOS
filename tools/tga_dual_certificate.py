"""Independent, bounded dual-family verification for finite monotone gap models.

The certificate checks authored route semantics only, not mathematical proofs.
Verification does not call the antichain generator or its hitting-set solver.
"""
import hashlib
import json
from collections import deque
from dataclasses import dataclass


class VerificationLimitError(RuntimeError):
    """No verification verdict; the caller must not credit partial work."""


@dataclass(frozen=True)
class Limits:
    max_nodes: int = 20_000
    max_edges: int = 100_000
    max_open: int = 512
    max_sets: int = 20_000
    max_literals: int = 200_000
    max_work: int = 10_000_000
    max_branches: int = 100_000

    def __post_init__(self):
        if any(type(v) is not int or v < 1 for v in vars(self).values()):
            raise ValueError("limits must be positive integers")


class Budget:
    def __init__(self, limits):
        self.limits = limits
        self.work = self.branches = self.closures = 0

    def tick(self, amount=1):
        self.work += amount
        if self.work > self.limits.max_work:
            raise VerificationLimitError("verification work limit")

    def branch(self):
        self.branches += 1
        if self.branches > self.limits.max_branches:
            raise VerificationLimitError("coverage branch limit")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


class Model:
    """Compile independently into a forward-chaining rule incidence index."""
    def __init__(self, graph, target, budget):
        if len(graph) > budget.limits.max_nodes:
            raise VerificationLimitError("node limit")
        require(isinstance(target, str) and target in graph, "unknown target")
        require(all(type(k) is str and k for k in graph), "invalid claim ID")
        self.target = target
        self.budget = budget
        self.leaves, self.seeds = set(), set()
        self.rules, self.watchers = [], {k: [] for k in graph}
        self.graph_data = {}
        edges = 0
        for key in sorted(graph):
            c = graph[key]
            budget.tick()
            require(type(c.label) is str and type(c.note) is str, "invalid claim text")
            require(c.state in ("open", "derived", "established_external"), "invalid state")
            require(isinstance(c.routes, (tuple, list)), "invalid routes")
            require(bool(c.routes) == (c.state == "derived"), "invalid leaf or derived routes")
            if c.state == "open":
                self.leaves.add(key)
            if c.state == "established_external":
                self.seeds.add(key)
            routes = []
            for route in c.routes:
                require(isinstance(route, (tuple, list)) and route, "empty/invalid route")
                parents = set()
                for dep in route:
                    budget.tick()
                    edges += 1
                    if edges > budget.limits.max_edges:
                        raise VerificationLimitError("edge limit")
                    require(type(dep) is str and dep in graph, "missing dependency")
                    parents.add(dep)
                rid = len(self.rules)
                self.rules.append((key, len(parents)))
                for dep in sorted(parents):
                    self.watchers[dep].append(rid)
                routes.append(list(route))
            self.graph_data[key] = {"label": c.label, "note": c.note,
                                    "state": c.state, "routes": routes}
        if len(self.leaves) > budget.limits.max_open:
            raise VerificationLimitError("open-leaf limit")
        self.leaf_order = sorted(self.leaves)

    def closes(self, enabled, *, trace=None):
        """Grounded queue decision; optional trace requests complete saturation."""
        if trace is not None:
            require(type(trace) is dict and not trace, "trace must be an empty dict")
            require(set(enabled) <= self.leaves, "enabled non-open claim")
        b = self.budget
        b.closures += 1
        b.tick(len(self.rules) + len(enabled) + len(self.seeds) + 1)
        remaining = [count for _, count in self.rules]
        known = self.seeds | set(enabled)
        queue = deque(sorted(known))
        if trace is not None:
            trace["initial"] = sorted(known)
            trace["steps"] = []
        while queue:
            key = queue.popleft()
            b.tick()
            if key == self.target and trace is None:
                return True
            for rid in self.watchers[key]:
                b.tick()
                remaining[rid] -= 1
                if remaining[rid] == 0:
                    head = self.rules[rid][0]
                    if head not in known:
                        known.add(head)
                        queue.append(head)
                        if trace is not None:
                            trace["steps"].append({"rule": rid, "head": head})
        if trace is not None:
            trace["known"] = sorted(known)
        return self.target in known


def families(completions, blockers, model):
    """Require canonical unique lists and bounded total certificate size."""
    budget = model.budget
    require(type(completions) is list and type(blockers) is list, "families must be lists")
    if len(completions) + len(blockers) > budget.limits.max_sets:
        raise VerificationLimitError("certificate set limit")
    total = 0
    result = []
    for family in (completions, blockers):
        prior = None
        sets = []
        for row in family:
            require(type(row) is list, "certificate set must be a list")
            total += len(row)
            if total > budget.limits.max_literals:
                raise VerificationLimitError("certificate literal limit")
            budget.tick(len(row) + 1)
            require(all(type(x) is str and x in model.leaves for x in row), "non-open leaf")
            require(row == sorted(set(row)), "noncanonical or duplicate leaf")
            order = (len(row), row)
            require(prior is None or prior < order, "noncanonical or duplicate set")
            prior = order
            sets.append(frozenset(row))
        result.append(sets)
    return result


def uncovered_assignment(clauses, n, budget, *, transcript=None):
    """Independent iterative Boolean search with unit propagation.

    Returns one satisfying assignment or None only after exhaustive pruning.
    Clause literals are signed 1-based variable IDs. No external SAT solver.
    """
    if transcript is not None:
        require(type(transcript) is list and not transcript, "empty transcript required")
    pending = [{}]
    while pending:
        assignment = pending.pop()
        budget.branch()
        while True:
            changed, conflict, unresolved = False, False, None
            for clause in clauses:
                budget.tick()
                free = []
                satisfied = False
                for lit in clause:
                    budget.tick()
                    value = assignment.get(abs(lit))
                    if value is None:
                        free.append(lit)
                    elif value == (lit > 0):
                        satisfied = True
                        break
                if satisfied:
                    continue
                if not free:
                    conflict = True
                    break
                if len(free) == 1:
                    lit = free[0]
                    assignment[abs(lit)] = lit > 0
                    changed = True
                elif unresolved is None or len(free) < len(unresolved):
                    unresolved = free
            if conflict:
                if transcript is not None:
                    transcript.append(["conflict"])
                break
            if changed:
                continue
            if unresolved is None:
                return [i for i in range(1, n + 1) if assignment.get(i, False)]
            # Deterministic depth-first split; both children cover the parent.
            var = abs(unresolved[0])
            if transcript is not None:
                transcript.append(["split", var])
            budget.tick(2 * len(assignment) + 2)
            positive, negative = dict(assignment), dict(assignment)
            positive[var], negative[var] = True, False
            pending.extend((negative, positive))
            break
    return None


def coverage_clauses(leaf_order, completions, blockers):
    """Encode validated families over the ordered selectable leaves only."""
    ids = {leaf: i + 1 for i, leaf in enumerate(leaf_order)}
    clauses = [tuple(-ids[x] for x in sorted(c)) for c in completions]
    clauses += [tuple(ids[x] for x in sorted(b)) for b in blockers]
    return clauses


def verify(graph, target, completions, blockers, *, limits=None):
    """Verify soundness, inclusion minimality, and completeness of both families.

    A completion C closes under C and fails under every one-element deletion.
    A blocker B fails under L\\B and closes if any one withheld leaf is restored.
    Monotonicity establishes local minimality. The uncovered-assignment CNF
    has one all-negative clause per completion and one all-positive clause
    per blocker. Its UNSAT result proves the two regions cover every assignment.
    Empty families and empty sets remain distinct. Cycles are grounded only.
    """
    budget = Budget(Limits() if limits is None else limits)
    model = Model(graph, target, budget)
    cs, bs = families(completions, blockers, model)
    for c in cs:
        require(model.closes(c), "unsound completion")
        for leaf in sorted(c):
            require(not model.closes(c - {leaf}), "nonminimal completion")
    for b in bs:
        enabled = model.leaves - b
        require(not model.closes(enabled), "unsound blocker")
        for leaf in sorted(b):
            require(model.closes(enabled | {leaf}), "nonminimal blocker")
    clauses = coverage_clauses(model.leaf_order, cs, bs)
    witness = uncovered_assignment(clauses, len(model.leaf_order), budget)
    if witness is not None:
        enabled = [model.leaf_order[i-1] for i in witness]
        raise ValueError("incomplete dual families; uncovered assignment: " + repr(enabled))
    status = "NO_GROUNDED_ROUTE" if not cs else "ROUTE_CLOSED" if cs == [frozenset()] else "BLOCKED"
    return {"schema": "remetheon.tga.dual-verification/1", "graph_sha256": digest(model.graph_data),
            "target": target, "status": status, "open_leaves": len(model.leaf_order),
            "completion_count": len(cs), "blocker_count": len(bs),
            "families_sha256": digest({"completions": completions, "blockers": blockers}),
            "coverage": "UNSAT_EXHAUSTIVE_BOUNDED_SEARCH",
            "closure_checks": budget.closures, "search_branches": budget.branches,
            "work_units": budget.work, "limits": vars(budget.limits),
            "verified_scope": "finite authored monotone routes under least grounded closure",
            "mathematical_certification": "NOT_CERTIFIED"}


def verify_packet(graph, target, packet, *, limits=None):
    """Bind to separately supplied trusted graph and target; ignore packet budgets."""
    require(type(packet) is dict and set(packet) == {
        "schema", "graph_sha256", "target", "completions", "blockers"},
        "packet schema")
    require(packet["schema"] == "remetheon.tga.dual-certificate/1"
            and packet["target"] == target, "packet binding")
    result = verify(graph, target, packet["completions"], packet["blockers"], limits=limits)
    require(result["graph_sha256"] == packet["graph_sha256"], "graph binding mismatch")
    return result
