"""Untrusted learned proof proposals, admitted only by the pinned kernel.

The provider receives the exact structured obligation, never benchmark labels.
No provider-generated Lean source, tactics, shell commands or axioms execute.
"""
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from remetheon.memory import general_theorem, mathlib_adapter, universal_ir
from remetheon.memory.theorem_memory import (
    ReplayFailure, _contract, _digest, _json,
)
from remetheon.memory.portable_theorems import export_records

MAX_REPLY = 262144
MAX_NODES = 4096
MAX_EXPANSION = 200000


class ProposalError(RuntimeError):
    """Unavailable or malformed untrusted provider output."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class HTTPSProposer:
    """OpenAI-compatible chat-completions provider; explicit operator opt-in.

    Configure an HTTPS endpoint and model identifier. The API key is read from
    MATHOS_PROVER_API_KEY, not from benchmark artifacts or command arguments.
    Only send goals that may be disclosed to the configured provider.
    """
    def __init__(self, endpoint, model, *, timeout=30, api_key=None):
        u = urllib.parse.urlsplit(endpoint)
        if (u.scheme != "https" or not u.hostname or u.username or u.password
                or u.fragment or u.query):
            raise ValueError("explicit HTTPS endpoint without credentials required")
        if type(model) is not str or not model.strip():
            raise ValueError("model identifier required")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("positive provider timeout required")
        self.endpoint, self.model, self.timeout = endpoint, model, timeout
        self.key = api_key if api_key is not None else os.getenv("MATHOS_PROVER_API_KEY")
        self.opener = urllib.request.build_opener(_NoRedirect())

    def __call__(self, request):
        body = {"model": self.model, "temperature": 0,
                "messages": [
                    {"role": "system", "content":
                     "Return only one JSON object with request_id and recipe. "
                     "Use a listed strategy or a closed UMIR proof term graph. "
                     "Recipe is exactly {kind:strategy,strategy:name} or "
                     "{kind:term,term:{nodes:[...],root:integer}}. "
                     "Use only supplied constants and syntax. Never output Lean source. "
                     "If unable, return recipe:null. Echo request_id exactly."},
                    {"role": "user", "content": _json(request)}]}
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        req = urllib.request.Request(self.endpoint, data=_json(body).encode(),
                                     headers=headers, method="POST")
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                raw = response.read(MAX_REPLY + 1)
            if len(raw) > MAX_REPLY:
                raise ProposalError("provider response exceeds budget")
            message = json.loads(raw)["choices"][0]["message"]["content"]
            if type(message) is not str or len(message.encode()) > MAX_REPLY:
                raise ProposalError("invalid provider message")
            return json.loads(message)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            # Do not include provider response text, URLs, tokens or secrets.
            raise ProposalError("provider unavailable or invalid JSON") from exc


def request_for(graph, profile, attempt):
    claim = _contract(profile, graph)
    if profile == mathlib_adapter.PROFILE:
        strategies, constants = mathlib_adapter.MATHLIB_STRATEGIES, mathlib_adapter.MATHLIB_CONSTANTS
    else:
        strategies, constants = general_theorem.STRATEGIES, universal_ir.INIT_CONSTANTS
    body = {"version": "proof-proposal/v1", "profile": profile, "graph": graph,
            "goal": claim["goal"], "goal_id": claim["id"], "attempt": attempt,
            "strategies": sorted(strategies), "constants": sorted(constants),
            "syntax": {k: list(v) for k, v in universal_ir._FIELDS.items()}}
    return {**body, "request_id": _digest(body)}


def _bounded_term(graph):
    """Bound untrusted DAG expansion before the existing exact renderer."""
    if type(graph) is not dict or set(graph) != {"nodes", "root"}:
        raise ValueError("invalid term graph")
    nodes = graph["nodes"]
    if type(nodes) is not list or len(nodes) > MAX_NODES:
        raise ValueError("provider node budget exceeded")
    costs = []
    total = 0
    for i, node in enumerate(nodes):
        if type(node) is not dict:
            raise ValueError("invalid node")
        op = node.get("op")
        if type(op) is not str or op not in universal_ir._FIELDS:
            raise ValueError("invalid op")
        refs = []
        for name in ("fn", "domain", "body", "left", "right", "arg"):
            if name in node:
                refs.append(node[name])
        if "args" in node:
            if type(node["args"]) is not list:
                raise ValueError("invalid args")
            refs.extend(node["args"])
        if any(type(j) is not int or not 0 <= j < i for j in refs):
            raise ValueError("invalid graph edge")
        cost = len(_json(node)) + 64 + sum(costs[j] for j in refs)
        total += cost
        if total > MAX_EXPANSION:
            raise ValueError("provider expansion budget exceeded")
        costs.append(cost)


def recipe_for(request, response):
    if (type(response) is not dict or set(response) != {"request_id", "recipe"}
            or response["request_id"] != request["request_id"]):
        raise ValueError("unbound provider response")
    recipe = response["recipe"]
    if recipe is None:
        return None
    if type(recipe) is not dict or len(_json(recipe).encode()) > MAX_REPLY:
        raise ValueError("invalid recipe")
    if set(recipe) == {"kind", "strategy"} and recipe["kind"] == "strategy":
        if type(recipe["strategy"]) is not str or recipe["strategy"] not in request["strategies"]:
            raise ValueError("strategy outside reviewed catalog")
    elif set(recipe) == {"kind", "term"} and recipe["kind"] == "term":
        _bounded_term(recipe["term"])
        _contract(request["profile"], recipe["term"])
    else:
        raise ValueError("only structured proof terms and reviewed strategies accepted")
    return recipe


def search(graph, profile, memory, proposer, *, actions):
    """Blind prove/refute interleaving with portable, kernel-replayed results."""
    from mathos.research.theorem_benchmark import negation
    if type(actions) is not int or actions < 1:
        raise ValueError("positive proposal budget required")
    targets = (graph, negation(graph))
    history = []
    start = time.monotonic()
    for i in range(actions):
        direction = "prove" if i % 2 == 0 else "refute"
        target = targets[i % 2]
        before = time.monotonic()
        root = None
        outcome = "unresolved"
        request = request_for(target, profile, i)
        try:
            recipe = recipe_for(request, proposer(request))
            if recipe is not None:
                root = memory.admit(target, recipe, profile=profile)
                item = memory.replay(root)
                claim = _contract(profile, target)
                if any(item["evidence"].get(k) != v for k, v in claim.items()):
                    raise ValueError("replayed wrong goal")
                outcome = "proved"
        except ReplayFailure as exc:
            root = None
            outcome = exc.report.get("status", "rejected")
        except ProposalError:
            root = None
            outcome = "unavailable"
        except (ValueError, TypeError, RecursionError, ArithmeticError):
            root = None
            outcome = "rejected"
        history.append({"direction": direction, "method": "external_proposer",
                        "outcome": outcome, "elapsed": time.monotonic() - before})
        if root is not None:
            return {"direction": direction, "root": root,
                    "records": list(export_records(memory, root)),
                    "attempts": history, "elapsed": time.monotonic() - start}
    return {"direction": "unresolved", "root": None, "records": [],
            "attempts": history, "elapsed": time.monotonic() - start}


def from_environment():
    endpoint = os.getenv("MATHOS_PROVER_ENDPOINT")
    model = os.getenv("MATHOS_PROVER_MODEL")
    if not endpoint or not model:
        raise ValueError("set MATHOS_PROVER_ENDPOINT and MATHOS_PROVER_MODEL")
    return HTTPSProposer(endpoint, model,
                         timeout=float(os.getenv("MATHOS_PROVER_TIMEOUT", "30")))
