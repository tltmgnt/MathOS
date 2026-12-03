"""Closed propositional contexts, with explicit hypothesis discharge.

Hypotheses are local assumptions, never theorem-memory facts. The persistent
identity is the exact curried goal H1 → ... → Hn → C. Only kernel replay
can establish it. This is an opt-in, incomplete propositional search layer;
dependent/open hypotheses and arbitrary tactic search are not supported.
"""
import json

from remetheon.memory.proof_discovery import ProofDiscovery, subgraph
from remetheon.memory.theorem_memory import (
    INIT_PROFILE, ReplayFailure, _append, _contract, _json,
)
from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


class ContextualDiscovery:
    def __init__(self, memory, hypotheses, conclusion, *, profile=INIT_PROFILE):
        if type(hypotheses) is not list:
            raise ValueError("hypotheses must be an ordered list of closed graphs")
        self.memory, self.profile = memory, profile
        self._hypotheses, self._conclusion = json.loads(_json([hypotheses, conclusion]))
        for graph in [*self._hypotheses, self._conclusion]:
            _contract(profile, graph)
        nodes = []
        domains = [_append(nodes, h) for h in self._hypotheses]
        root = _append(nodes, self._conclusion)
        for domain in reversed(domains):
            nodes.append({"op": "arrow", "left": domain, "right": root})
            root = len(nodes) - 1
        self._conditional = ({"nodes": nodes, "root": root} if domains else self._conclusion)
        self.goal_id = _contract(profile, self._conditional)["id"]
        self.target_id = _contract(profile, self._conclusion)["id"]

    @property
    def conditional_graph(self):
        return json.loads(_json(self._conditional))

    def agenda(self):
        """Use the existing durable closed-goal agenda; never seed it with H."""
        return ProofDiscovery(self.memory, self.conditional_graph, profile=self.profile)

    def local_term(self, *, limits=None):
        """Synthesize a closed lambda from exact assumptions, AND projections,
        AND/OR introduction, and True.intro. None is only search failure.

        Count graph visits/copies and generated nodes, not wall time or memory.
        No theorem records are read or written by this search.
        """
        budget = Budget(Limits() if limits is None else limits)
        nodes, facts, projected, attempted = [], {}, set(), set()

        def emit(node):
            budget.tick()
            if len(nodes) >= budget.limits.max_nodes:
                raise ResourceLimitError("contextual term node limit exceeded")
            nodes.append(node)
            return len(nodes) - 1

        def copy(graph):
            count = len(graph["nodes"])
            budget.tick(count)
            if len(nodes) + count > budget.limits.max_nodes:
                raise ResourceLimitError("contextual term node limit exceeded")
            return _append(nodes, graph)

        def key(graph):
            budget.tick(len(graph["nodes"]))
            return _contract(self.profile, graph)["goal"]

        def parts(graph):
            top = graph["nodes"][graph["root"]]
            budget.tick(len(graph["nodes"]))
            return [subgraph(graph, top[k]) for k in ("left", "right")]

        def ascribe(graph, term):
            return emit({"op": "ascribe", "left": term, "right": copy(graph)})

        def app(name, args):
            fn = emit({"op": "const", "name": name})
            return emit({"op": "app", "fn": fn, "args": args})

        domains = []
        pending = []
        for binder, hypothesis in enumerate(self._hypotheses):
            domain = copy(hypothesis)
            domains.append(domain)
            term = emit({"op": "var", "binder": binder})
            name = key(hypothesis)
            if name not in facts:
                facts[name] = ascribe(hypothesis, term)
                pending.append(hypothesis)
        while pending:
            graph = pending.pop()
            name = key(graph)
            if name in projected:
                continue
            projected.add(name)
            if graph["nodes"][graph["root"]]["op"] == "and":
                for constructor, child in zip(("And.left", "And.right"), parts(graph)):
                    child_key = key(child)
                    if child_key not in facts:
                        facts[child_key] = ascribe(child, app(constructor, [facts[name]]))
                        pending.append(child)

        # Finite postorder over the target's propositional AND/OR subformulas.
        # No implication elimination, unrestricted proof search or opening binders.
        pending = [(self._conclusion, False)]
        while pending:
            graph, expanded = pending.pop()
            name = key(graph)
            if name in facts or name in attempted:
                continue
            top = graph["nodes"][graph["root"]]
            if top == {"op": "const", "name": "True"}:
                facts[name] = ascribe(graph, emit({"op": "const", "name": "True.intro"}))
            elif top["op"] in ("and", "or"):
                children = parts(graph)
                if not expanded:
                    pending.append((graph, True))
                    pending.extend((child, False) for child in reversed(children))
                    continue
                left, right = (facts.get(key(c)) for c in children)
                if top["op"] == "and" and left is not None and right is not None:
                    facts[name] = ascribe(graph, app("And.intro", [left, right]))
                elif top["op"] == "or":
                    if left is not None:
                        facts[name] = ascribe(graph, app("Or.inl", [left]))
                    elif right is not None:
                        facts[name] = ascribe(graph, app("Or.inr", [right]))
            attempted.add(name)
        root = facts.get(key(self._conclusion))
        if root is None:
            return None
        for binder in reversed(range(len(domains))):
            root = emit({"op": "lambda", "binder": binder, "domain": domains[binder], "body": root})
        term = {"nodes": nodes, "root": root}
        _contract(self.profile, term)
        return term

    def _checked(self, rid, graph):
        item = self.memory.replay(rid)
        claim = _contract(self.profile, graph)
        if (item["record"]["profile"] != self.profile or item["term"] is None
                or item["evidence"].get("status") != "kernel_checked"
                or any(item["evidence"].get(k) != v for k, v in claim.items())):
            raise ValueError("exact exportable contextual dependency required")
        return item

    def prove_local(self, *, limits=None):
        """Admit only the conditional goal, then replay it. Never admit H or C."""
        scope = "conditional" if self._hypotheses else "unconditional"
        report = {"scope": scope, "goal": self.goal_id, "conclusion": self.target_id}
        try:
            term = self.local_term(limits=limits)
            if term is None:
                return {**report, "status": "unresolved"}
            rid = self.memory.admit(self.conditional_graph, {"kind": "term", "term": term},
                                    profile=self.profile)
            self._checked(rid, self._conditional)
        except ResourceLimitError:
            return {**report, "status": "deferred", "reason": "resource_limit"}
        except ReplayFailure as exc:
            status = exc.report.get("status")
            return {**report, "status": "deferred" if status in ("deferred", "unavailable")
                    else "candidate_rejected"}
        return {**report, "status": "kernel_checked", "proof": rid}

    def discharge(self, conditional, assumptions):
        """Apply a checked conditional theorem to ordered checked hypotheses.

        All dependencies must be exact and exportable in this profile.
        The existing compose recipe records their IDs for transitive replay
        and quarantine. A partial list cannot establish the bare conclusion.
        """
        if type(assumptions) is not list or len(assumptions) != len(self._hypotheses):
            raise ValueError("all ordered hypotheses require proof records")
        self._checked(conditional, self._conditional)
        for rid, hypothesis in zip(assumptions, self._hypotheses):
            self._checked(rid, hypothesis)
        if not assumptions:
            return conditional
        rid = self.memory.compose(self._conclusion, conditional, assumptions, profile=self.profile)
        self._checked(rid, self._conclusion)
        return rid
