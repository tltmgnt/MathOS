"""Bounded autonomous research-objective selection within finite GF(2).

All hypotheses are proposals until independently replayed. Search feedback
never introduces unproved equations or changes verified-memory policy.
"""
from itertools import combinations, islice

from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.xor_abstraction import _key
from remetheon.memory.xor_topology import analyze_topology
from remetheon.memory.recursive_optimization import RecursiveOptimizer
from remetheon.memory.xor_transfer import PROVED
from remetheonx import autonomy

MAX_SEEDS = 8
MAX_EVALUATIONS = 48
MAX_PAIR_CHECKS = 4096
MAX_DEPTH = 8


def _eq(key):
    return {"variables": list(key[0]), "rhs": key[1]}


def _bounded(value, cap):
    if type(value) is not int or not 1 <= value <= cap:
        raise ValueError("frontier budget")


def _problem(state, key):
    return {"id": "frontier-candidate", "axioms": state["axioms"],
            "conclusion": _eq(key)}


def _verify_result(knowledge, p, result):
    """Check a proof with a consistency witness or an explicit countermodel."""
    target = xor_problem(p)
    rows, names = autonomy._rows(target)
    if result["status"] == PROVED:
        model = result.get("axiom_model")
        if model is None:
            model = next((a for a in range(1 << len(names))
                          if all(autonomy._holds(row, a) for row in rows)), None)
        cert = {"indices": result["certificate_indices"], "axiom_model": model}
        if not knowledge.registry.verify(encode(XOR, target), cert):
            raise RuntimeError("frontier certificate replay failed")
        return cert
    if result["status"] == "COUNTERMODEL_FOUND":
        model = result["countermodel"]
        if (set(model) != set(names)
                or any(type(v) is not int or v not in (0, 1) for v in model.values())):
            raise RuntimeError("invalid frontier countermodel")
        def holds(eq):
            return sum(model[v] for v in eq["variables"]) % 2 == eq["rhs"]
        if not all(holds(a) for a in target["axioms"]) or holds(target["conclusion"]):
            raise RuntimeError("frontier countermodel replay failed")
        return None
    # Consistency is checked at seed admission; no other status is expected.
    raise RuntimeError("unexpected frontier result: " + result["status"])


def explore_frontier(knowledge, seeds, *, max_evaluations=MAX_EVALUATIONS,
                     max_pair_checks=MAX_PAIR_CHECKS, max_depth=MAX_DEPTH,
                     persist=False, persistent_feedback=False, metacognition=False,
                     schema_abstraction=False):
    """Select, test and recursively expand new objectives from bounded seeds.

    The seed conclusion guides priority; no goal is assumed. Topological
    missing premises are conjectures. Pairwise sums of checked facts propose
    further objectives, and countermodels may trigger an opposite-RHS test.
    """
    for v, cap in ((max_evaluations, MAX_EVALUATIONS),
                   (max_pair_checks, MAX_PAIR_CHECKS), (max_depth, MAX_DEPTH)):
        _bounded(v, cap)
    if any(type(v) is not bool for v in (persist, persistent_feedback, metacognition, schema_abstraction)):
        raise ValueError("persistence flag")
    raw_seeds = list(islice(seeds, MAX_SEEDS + 1))
    if not 1 <= len(raw_seeds) <= MAX_SEEDS:
        raise ValueError("seed count")
    states, seen, seed_reports = [], set(), []
    for raw in raw_seeds:
        p = xor_problem(raw)
        # Canonical row order for this session; output certificates bind it.
        p["axioms"] = sorted(p["axioms"], key=_key)
        fingerprint = _h(encode(XOR, p))
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        rows, names = autonomy._rows(p)
        model = next((a for a in range(1 << len(names))
                      if all(autonomy._holds(row, a) for row in rows)), None)
        if model is None:
            evidence = autonomy.prove(p)
            if (evidence["status"] != "INCONSISTENT_AXIOMS"
                    or not autonomy.check_certificate(rows, evidence["certificate_indices"])):
                raise RuntimeError("seed inconsistency replay failed")
            seed_reports.append({"seed_id": raw["id"], "fingerprint": fingerprint,
                                 "status": "inconsistent", "evidence": evidence,
                                 "problem": p})
            continue
        topology = analyze_topology(knowledge, p)
        axioms = {_key(a) for a in p["axioms"]}
        state = {"seed_id": raw["id"], "fingerprint": fingerprint,
                 "axioms": p["axioms"], "goal": _key(p["conclusion"]),
                 "known": {key: 0 for key in axioms}, "pending": {}, "tested": set(),
                 "pair_seen": set(), "attempts": 0,
                 "frontier": {_key(a) for a in topology["unresolved"]
                              if _key(a) != _key(p["conclusion"])}}
        states.append(state)
        seed_reports.append({"seed_id": raw["id"], "fingerprint": fingerprint,
                             "status": "consistent", "problem": p, "topology": topology,
                             "axiom_model": model})

    pairs = 0
    pair_truncated = False

    def propose(state, key, origin, depth, parents=()):
        if (not key[0] or key in state["known"] or key in state["tested"]
                or depth > max_depth):
            return
        rank = ({"topological-gap": 0, "countermodel-refinement": 1,
                 "pairwise": 2}[origin], int(key != state["goal"]), len(key[0]), depth, key)
        old = state["pending"].get(key)
        if old is None or rank < old["rank"]:
            state["pending"][key] = {"rank": rank, "origin": origin,
                                     "depth": depth, "parents": parents}

    def expand(state):
        nonlocal pairs, pair_truncated
        for a, b in combinations(sorted(state["known"]), 2):
            if (a, b) in state["pair_seen"]:
                continue
            if pairs >= max_pair_checks:
                pair_truncated = True
                return
            pairs += 1
            state["pair_seen"].add((a, b))
            key = (tuple(sorted(set(a[0]) ^ set(b[0]))), a[1] ^ b[1])
            depth = 1 + max(state["known"][a], state["known"][b])
            propose(state, key, "pairwise", depth, (a, b))

    for state in states:
        for key in sorted(state["frontier"]):
            propose(state, key, "topological-gap", 1)
        expand(state)

    if schema_abstraction:
        from remetheon.memory.higher_abstraction import SchemaOptimizer
        optimizer = SchemaOptimizer(knowledge, persistent_feedback=persistent_feedback,
                                    metacognition=metacognition)
    elif metacognition:
        from remetheon.memory.research_metacognition import MetacognitiveOptimizer
        optimizer = MetacognitiveOptimizer(knowledge, persistent_feedback=persistent_feedback)
    else:
        optimizer = RecursiveOptimizer(knowledge, persistent_feedback=persistent_feedback)
    records = []
    while len(records) < max_evaluations:
        active = [s for s in states if s["pending"]]
        if not active:
            break
        # Fairness across seeds before local research-value ranking.
        state = min(active, key=lambda s: (s["attempts"],
                    min(q["rank"] for q in s["pending"].values()), s["fingerprint"]))
        key = min(state["pending"], key=lambda k: state["pending"][k]["rank"])
        proposal = state["pending"].pop(key)
        state["tested"].add(key)
        state["attempts"] += 1
        p = _problem(state, key)
        statement = encode(XOR, xor_problem(p))
        was_known = knowledge.lookup(_h(statement)) is not None
        result = optimizer.prove(p, persist=False)
        cert = _verify_result(knowledge, p, result)
        record = {"seed_id": state["seed_id"], "seed_fingerprint": state["fingerprint"],
                  "problem": p, "origin": proposal["origin"], "depth": proposal["depth"],
                  "parents": [_eq(k) for k in proposal["parents"]],
                  "result": result, "certificate": cert, "was_in_verified_memory": was_known,
                  "admitted_id": None, "novelty_established": False}
        if cert is not None:
            # Independent replay precedes optional admission and recursive use.
            if persist:
                try:
                    record["admitted_id"] = knowledge.admit(
                        statement, cert, dependencies=tuple(result.get("source_ids", ())))
                except ValueError:
                    record["storage_unavailable"] = True
            state["known"][key] = proposal["depth"]
            expand(state)
        elif proposal["origin"] != "countermodel-refinement":
            # A countermodel refutes this entailment, not the opposite.
            # The opposite must be tested separately and never assumed.
            opposite = (key[0], key[1] ^ 1)
            propose(state, opposite, "countermodel-refinement",
                    proposal["depth"] + 1, (key,))
        records.append(record)
    pending = sum(len(s["pending"]) for s in states)
    return {"schema_version": 1, "seeds": seed_reports, "records": records,
            "summary": {"evaluations": len(records),
                        "verified": sum(r["certificate"] is not None for r in records),
                        "countermodels": sum(r["certificate"] is None for r in records),
                        "admitted": sum(r["admitted_id"] is not None for r in records),
                        "recursive_pairwise": sum(r["origin"] == "pairwise" and r["depth"] > 1
                                                  for r in records),
                        "pair_checks": pairs, "pending": pending},
            "evaluation_truncated": pending > 0 and len(records) == max_evaluations,
            "pair_truncated": pair_truncated,
            "scope": "bounded finite GF(2) candidate frontier; no global novelty claim"}
