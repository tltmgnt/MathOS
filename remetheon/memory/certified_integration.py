"""Portable, replay-gated transformation chains for bounded Boolean research.

Every state has the same explicit variable universe. Edges preserve its
entire model set, not just satisfiability. No stored code is executed.
"""
import json
from itertools import combinations, islice

from remetheon.memory.cross_domain_discovery import (
    _input, _holds, _goal, recognize_affine, verify_correspondence,
    hybrid_prove, verify_hybrid, MAX_CANDIDATES,
)
from remetheon.memory.registry import RUP, encode
from remetheon.memory.store import _h
from remetheon.memory.xor_transfer import PROVED
from remetheonx import autonomy

MAX_STEPS = 3
MAX_BUNDLE_BYTES = 2_000_000


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _cnf(n, clauses):
    return {"kind": "cnf", "n": n, "clauses": _input(n, clauses)}


def _models(state):
    n = state["n"]
    if state["kind"] == "cnf":
        if set(state) != {"kind", "n", "clauses"}:
            raise ValueError("CNF state fields")
        clauses = _input(n, state["clauses"])
        return {a for a in range(1 << n) if _holds(clauses, a)}
    if state["kind"] != "affine" or set(state) != {"kind", "n", "axioms"}:
        raise ValueError("state kind")
    _input(n, [])
    axioms = state["axioms"]
    if type(axioms) is not list or not 1 <= len(axioms) <= n + 1:
        raise ValueError("affine state rows")
    rows = []
    for e in axioms:
        if _goal(n, e) != e:
            raise ValueError("noncanonical equation")
        rows.append((sum(1 << (int(v[1:]) - 1) for v in e["variables"]), e["rhs"]))
    return {a for a in range(1 << n)
            if all((m & a).bit_count() % 2 == b for m, b in rows)}


def _normalize(state):
    n = state["n"]
    clauses = _input(n, state["clauses"])
    unique = set()
    for clause in clauses:
        literals = set(clause)
        if any(-x in literals for x in literals):
            continue
        unique.add(tuple(sorted(literals)))
    return _cnf(n, [list(c) for c in sorted(unique)])


def _encode_affine(state):
    # Build parity-blocking clauses in the explicit shared variable universe.
    _models(state)
    clauses = []
    for eq in state["axioms"]:
        vs = [int(v[1:]) for v in eq["variables"]]
        for a in range(1 << len(vs)):
            if a.bit_count() % 2 != eq["rhs"]:
                clauses.append([-v if a & (1 << i) else v for i, v in enumerate(vs)])
    return _normalize(_cnf(state["n"], clauses))


def _edge(rule, before, after, witness=None):
    return {"rule": rule, "before": before, "after": after, "witness": witness}


def verify_chain(chain):
    """Replay local rules, exact adjacency, and assignment-level equivalence."""
    try:
        if type(chain) is not dict or set(chain) != {"version", "start", "steps", "end"}:
            return False
        if chain["version"] != "boolean-transform/v1":
            return False
        steps = chain["steps"]
        if type(steps) is not list or len(steps) > MAX_STEPS:
            return False
        current = chain["start"]
        if current["kind"] != "cnf":
            return False
        models = _models(current)
        for step in steps:
            if set(step) != {"rule", "before", "after", "witness"} or step["before"] != current:
                return False
            after = step["after"]
            if after["n"] != current["n"] or _models(after) != models:
                return False
            rule, witness = step["rule"], step["witness"]
            if rule == "cnf-normalize":
                if current["kind"] != "cnf" or witness is not None or after != _normalize(current):
                    return False
            elif rule == "cnf-to-affine":
                if current["kind"] != "cnf" or not verify_correspondence(witness):
                    return False
                if witness["status"] not in ("affine", "empty") or witness["cnf"] != current["clauses"]:
                    return False
                if witness["n"] != current["n"] or after != {
                        "kind": "affine", "n": current["n"], "axioms": witness["axioms"]}:
                    return False
            elif rule == "affine-to-cnf":
                if current["kind"] != "affine" or witness is not None or after != _encode_affine(current):
                    return False
            else:
                return False
            current = after
        return current == chain["end"] and current["kind"] == "cnf"
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
        return False


def plan_transformations(n, cnf, *, roundtrip=True):
    """Deterministic bounded path: normalize, optionally recognize and reencode.

    Nonaffine inputs and encodings exceeding the target budget remain CNF.
    The planner does not optimize path cost or claim a shortest path.
    """
    if type(roundtrip) is not bool:
        raise ValueError("roundtrip flag")
    start = _cnf(n, cnf)
    current = _normalize(start)
    steps = [] if current == start else [_edge("cnf-normalize", start, current)]
    if roundtrip:
        report = recognize_affine(n, current["clauses"])
        if not verify_correspondence(report):
            raise RuntimeError("recognition replay failed")
        if report["status"] != "nonaffine":
            affine = {"kind": "affine", "n": n, "axioms": report["axioms"]}
            try:
                target = _encode_affine(affine)
            except ValueError:
                target = None  # target representation exceeds the existing CNF cap
            if target is not None:
                steps += [_edge("cnf-to-affine", current, affine, report),
                          _edge("affine-to-cnf", affine, target)]
                current = target
    chain = {"version": "boolean-transform/v1", "start": start, "steps": steps, "end": current}
    if not verify_chain(chain):
        raise RuntimeError("transformation chain replay failed")
    return chain


def _query(state, goal):
    # Independent construction of the original CNF with the negated goal.
    vs = [int(v[1:]) for v in goal["variables"]]
    blocked = [[-v if a & (1 << i) else v for i, v in enumerate(vs)]
               for a in range(1 << len(vs)) if a.bit_count() % 2 == goal["rhs"]]
    return state["clauses"] + blocked


def verify_bundle(registry, bundle):
    """Reconstruct chain and endpoint proof; transfer status to original seed.

    The digest is for accidental corruption, not authentication. The
    independent source truth-table classification binds the exported result.
    """
    try:
        if type(bundle) is not dict or set(bundle) != {"body", "sha256"}:
            return False
        body = bundle["body"]
        payload = _json(body)
        if len(payload.encode("utf-8")) > MAX_BUNDLE_BYTES or _h(payload) != bundle["sha256"]:
            return False
        if set(body) != {"version", "chain", "goal", "evidence", "source_status"}:
            return False
        if body["version"] != "research-bundle/v1" or not verify_chain(body["chain"]):
            return False
        chain = body["chain"]
        start, end = chain["start"], chain["end"]
        goal = _goal(start["n"], body["goal"])
        evidence = body["evidence"]
        if goal != body["goal"] or evidence["goal"] != goal:
            return False
        report = evidence["correspondence"]
        if report["n"] != end["n"] or report["cnf"] != end["clauses"]:
            return False
        if not verify_hybrid(registry, evidence):
            return False
        models = _models(start)
        query = _query(start, goal)
        counter = any(_holds(query, a) for a in models)
        expected = "INCONSISTENT_AXIOMS" if not models else "COUNTERMODEL_FOUND" if counter else PROVED
        return body["source_status"] == evidence["status"] == expected
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
        return False


def export_proof(knowledge, n, cnf, goal, *, roundtrip=True):
    """Produce a portable data-only proof bundle without modifying memory."""
    chain = plan_transformations(n, cnf, roundtrip=roundtrip)
    goal = _goal(n, goal)
    evidence = hybrid_prove(knowledge, n, chain["end"]["clauses"], goal, persist=False)
    body = {"version": "research-bundle/v1", "chain": chain, "goal": goal,
            "evidence": evidence, "source_status": evidence["status"]}
    bundle = {"body": body, "sha256": _h(_json(body))}
    if not verify_bundle(knowledge.registry, bundle):
        raise RuntimeError("portable proof replay failed")
    return bundle


def replay_and_admit(knowledge, bundle):
    """Explicitly replay then admit only endpoint SAT/RUP evidence.

    The full transformation proof remains the portable bundle. No claims
    about unrecorded provenance or automatic admission of source theorems.
    """
    if not verify_bundle(knowledge.registry, bundle):
        raise ValueError("invalid research bundle")
    evidence = bundle["body"]["evidence"]
    return knowledge.admit(evidence["sat_statement"], evidence["sat_certificate"])


def integrated_discovery(knowledge, n, cnf, *, limit=MAX_CANDIDATES):
    """Bounded end-to-end research with portable checked evidence per goal."""
    _input(n, cnf)
    if type(limit) is not int or not 1 <= limit <= MAX_CANDIDATES:
        raise ValueError("candidate bound")
    if not _models(_cnf(n, cnf)):
        return {"records": [], "stop_reason": "inconsistent_seed", "truncated": False}
    goals = ({"variables": [f"x{i+1}" for i in vs], "rhs": rhs}
             for width in range(1, min(3, n) + 1)
             for vs in combinations(range(n), width) for rhs in (0, 1))
    candidates = list(islice(goals, limit + 1))
    records = [export_proof(knowledge, n, cnf, g) for g in candidates[:limit]]
    return {"records": records, "truncated": len(candidates) > limit,
            "verified": sum(b["body"]["source_status"] == PROVED for b in records),
            "scope": "bounded parity objectives; novelty not established"}
