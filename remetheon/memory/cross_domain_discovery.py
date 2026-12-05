"""Bounded CNF-to-affine recognition and hybrid certified discovery.

No arbitrary CNF is assumed affine. Correspondences are independently
checked on every assignment; source decisions use the reference RUP/SAT
checker and target algebra uses the existing XOR registry.
"""
from itertools import combinations, islice

from remetheon.memory.registry import RUP, XOR, encode, xor_problem
from remetheon.memory.mathematical_ir import MathematicalObject, _rup_tree
from remetheon.memory.higher_abstraction import SchemaOptimizer
from remetheon.memory.xor_transfer import PROVED
from remetheonx import autonomy

MAX_VARIABLES = 6
MAX_CLAUSES = 128
MAX_LITERALS = 768
MAX_CANDIDATES = 24


def _input(n, cnf):
    if type(n) is not int or not 0 <= n <= MAX_VARIABLES:
        raise ValueError("CNF variable bound")
    if type(cnf) is not list or len(cnf) > MAX_CLAUSES:
        raise ValueError("CNF clause bound")
    count = 0
    for clause in cnf:
        if type(clause) is not list:
            raise ValueError("CNF clause type")
        count += len(clause)
        if count > MAX_LITERALS or any(type(x) is not int or not 0 < abs(x) <= n for x in clause):
            raise ValueError("CNF literal bound")
    return [list(c) for c in cnf]


def _holds(cnf, a):
    return all(any(bool(a & (1 << (abs(x) - 1))) == (x > 0) for x in c) for c in cnf)


def _eq(mask, rhs, n):
    return {"variables": [f"x{i+1}" for i in range(n) if mask & (1 << i)], "rhs": rhs}


def _mask(eq):
    return sum(1 << (int(v[1:]) - 1) for v in eq["variables"])


def _basis(vectors):
    pivots = {}
    for v in vectors:
        while v:
            i = v.bit_length() - 1
            if i not in pivots:
                pivots[i] = v
                yield v
                break
            v ^= pivots[i]


def recognize_affine(n, cnf):
    """Recover an affine system exactly, or exhibit failure of affine closure.

    Empty solution sets use 0=1, full spaces use 0=0. Tautologies x_i+x_i
    are not needed: the explicit n preserves unconstrained coordinates.
    """
    cnf = _input(n, cnf)
    models = [a for a in range(1 << n) if _holds(cnf, a)]
    if not models:
        return {"n": n, "cnf": cnf, "status": "empty", "axioms": [_eq(0, 1, n)],
                "model_count": 0, "dimension": None}
    anchor = models[0]
    members = set(models)
    differences = [a ^ anchor for a in models]
    for a in models:
        for b in models:
            missing = a ^ b ^ anchor
            if missing not in members:
                return {"n": n, "cnf": cnf, "status": "nonaffine",
                        "model_count": len(models),
                        "closure_witness": {"anchor": anchor, "a": a, "b": b, "missing": missing}}
    normals = [m for m in range(1, 1 << n)
               if all((m & d).bit_count() % 2 == 0 for d in differences)]
    basis = list(_basis(normals))
    axioms = [_eq(m, (m & anchor).bit_count() % 2, n) for m in basis]
    return {"n": n, "cnf": cnf, "status": "affine",
            "axioms": axioms or [_eq(0, 0, n)], "model_count": len(models),
            "dimension": n - len(basis)}


def verify_correspondence(report):
    """Replay equality of all assignments, or a concrete nonaffine witness."""
    try:
        if type(report) is not dict:
            return False
        n = report["n"]
        cnf = _input(n, report["cnf"])
        models = {a for a in range(1 << n) if _holds(cnf, a)}
        if type(report["model_count"]) is not int or report["model_count"] != len(models):
            return False
        status = report["status"]
        if status == "nonaffine":
            w = report["closure_witness"]
            if set(w) != {"anchor", "a", "b", "missing"} or any(
                    type(v) is not int or not 0 <= v < 1 << n for v in w.values()):
                return False
            return (all(w[k] in models for k in ("anchor", "a", "b"))
                    and w["missing"] == w["a"] ^ w["b"] ^ w["anchor"]
                    and w["missing"] not in models)
        if status not in ("empty", "affine"):
            return False
        axioms = report["axioms"]
        if type(axioms) is not list or not 1 <= len(axioms) <= n + 1:
            return False
        valid = {f"x{i+1}" for i in range(n)}
        for e in axioms:
            if (autonomy._equation(e) != e or not set(e["variables"]) <= valid):
                return False
        rows = [(_mask(e), e["rhs"]) for e in axioms]
        reconstructed = {a for a in range(1 << n)
                         if all((m & a).bit_count() % 2 == b for m, b in rows)}
        if reconstructed != models:
            return False
        if status == "empty":
            return not models and report["dimension"] is None
        d = report["dimension"]
        return bool(models) and type(d) is int and 0 <= d <= n and len(models) == 1 << d
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError):
        return False


def _goal(n, goal):
    e = autonomy._equation(goal)
    if not set(e["variables"]) <= {f"x{i+1}" for i in range(n)}:
        raise ValueError("goal outside CNF universe")
    return e


def _query(report, goal):
    n = report["n"]
    mask = _mask(goal)
    clauses = []
    variables = [i+1 for i in range(n) if mask & (1 << i)]
    for a in range(1 << len(variables)):
        # Negated goal: forbid assignments satisfying the original goal.
        if a.bit_count() % 2 == goal["rhs"]:
            clauses.append([-v if a & (1 << i) else v for i, v in enumerate(variables)])
    return report["cnf"] + clauses


def _algebra_problem(report, goal):
    return {"id": "hybrid-query", "axioms": report["axioms"], "conclusion": goal}


def _consistent_witness(report, goal):
    p = _algebra_problem(report, goal)
    rows, names = autonomy._rows(p)
    return next((a for a in range(1 << len(names))
                 if all(autonomy._holds(row, a) for row in rows)), None)


def verify_hybrid(registry, evidence):
    """Replay the correspondence, both domain certificates and status binding."""
    try:
        report = evidence["correspondence"]
        if not verify_correspondence(report):
            return False
        n = report["n"]
        goal = _goal(n, evidence["goal"])
        if goal != evidence["goal"]:
            return False
        query = _query(report, goal)
        source = MathematicalObject.parse(registry, evidence["sat_statement"])
        claim = source.statement
        if evidence.get("sat_id") is not None and evidence["sat_id"] != source.object_id:
            return False
        status = evidence["status"]
        sat = evidence["sat_certificate"]
        decision = "sat" if status == "COUNTERMODEL_FOUND" else "unsat"
        if claim != encode(RUP, {"cnf": query, "decision": decision}) or not source.replay(registry, sat):
            return False
        if status == "INCONSISTENT_AXIOMS":
            if report["model_count"] != 0:
                return False
        elif status == PROVED:
            if report["model_count"] == 0:
                return False
        elif status != "COUNTERMODEL_FOUND":
            return False
        if report["status"] == "nonaffine":
            # SAT-only fallback cannot claim an XOR proof.
            return (evidence["algebra"] is None and evidence.get("xor_id") is None
                    and status != "INCONSISTENT_AXIOMS")
        algebra = evidence["algebra"]
        p = xor_problem(_algebra_problem(report, goal))
        rows, names = autonomy._rows(p)
        if algebra["statement"] != encode(XOR, p) or algebra["status"] != status:
            return False
        if evidence.get("xor_id") is not None:
            obj = MathematicalObject.parse(registry, algebra["statement"])
            if status != PROVED or evidence["xor_id"] != obj.object_id:
                return False
        cert = algebra["certificate"]
        if status == PROVED:
            return registry.verify(algebra["statement"], cert)
        if status == "INCONSISTENT_AXIOMS":
            return set(cert) == {"indices"} and autonomy.check_certificate(rows, cert["indices"])
        if set(cert) != {"model"} or set(cert["model"]) != set(names):
            return False
        model = cert["model"]
        if any(type(v) is not int or v not in (0, 1) for v in model.values()):
            return False
        # Bind the same projected assignment in both domains.
        assignment = {abs(lit): int(lit > 0) for lit in sat["model"]}
        if set(assignment) != set(range(1, n + 1)):
            return False
        if any(assignment[int(v[1:])] != model[v] for v in names):
            return False
        value = sum(model[v] << i for i, v in enumerate(names))
        expanded, _ = autonomy._rows(p, negate=True)
        return all(autonomy._holds(row, value) for row in expanded)
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError, RecursionError):
        return False


def hybrid_prove(knowledge, n, cnf, goal, *, persist=False, optimizer=None):
    """Recognize affine CNF; route XOR if exact, otherwise use bounded SAT.

    Both domains are independently checked. Optional persistence admits only
    checked records; the cross-domain edge is provenance, not equivalence.
    """
    if type(persist) is not bool:
        raise ValueError("persistence flag")
    report = recognize_affine(n, cnf)
    if not verify_correspondence(report):
        raise RuntimeError("affine correspondence replay failed")
    goal = _goal(n, goal)
    query = _query(report, goal)
    witness = next((a for a in range(1 << n) if _holds(query, a)), None)
    if not report["model_count"]:
        status = "INCONSISTENT_AXIOMS"
    elif witness is not None:
        status = "COUNTERMODEL_FOUND"
    else:
        status = PROVED
    if witness is None:
        decision = "unsat"
        # Only variables present in the actual CNF may occur in RUP additions.
        variables = sorted({abs(x) for c in query for x in c})
        proof = [[variables[abs(x)-1] if x > 0 else -variables[abs(x)-1] for x in clause]
                 for clause in _rup_tree(len(variables))]
        sat = {"proof": proof}
    else:
        decision = "sat"
        sat = {"model": [i+1 if witness & (1 << i) else -(i+1) for i in range(n)]}
    algebra = None
    route = "sat-only"
    if report["status"] != "nonaffine":
        p = _algebra_problem(report, goal)
        engine = optimizer if optimizer is not None else SchemaOptimizer(knowledge, metacognition=True)
        result = engine.prove(p, persist=False)
        if result["status"] != status:
            raise RuntimeError("SAT and algebra disagree")
        if status == PROVED:
            model = result.get("axiom_model")
            if model is None:
                model = _consistent_witness(report, goal)
            cert = {"indices": result["certificate_indices"], "axiom_model": model}
        elif status == "INCONSISTENT_AXIOMS":
            cert = {"indices": result["certificate_indices"]}
        else:
            _, names = autonomy._rows(xor_problem(p))
            cert = {"model": {v: int(bool(witness & (1 << (int(v[1:])-1)))) for v in names}}
        algebra = {"statement": encode(XOR, xor_problem(p)), "status": status,
                   "certificate": cert, "source_ids": result.get("source_ids", [])}
        route = result["mode"]
    evidence = {"correspondence": report, "goal": goal, "status": status,
                "sat_statement": encode(RUP, {"cnf": query, "decision": decision}),
                "sat_certificate": sat, "algebra": algebra, "route": route,
                "novelty_established": False, "sat_id": None, "xor_id": None}
    if not verify_hybrid(knowledge.registry, evidence):
        raise RuntimeError("hybrid certificate replay failed")
    if persist:
        try:
            evidence["sat_id"] = knowledge.admit(evidence["sat_statement"], sat)
            if status == PROVED and algebra is not None:
                deps = tuple(sorted(set(algebra["source_ids"]) | {evidence["sat_id"]}))
                evidence["xor_id"] = knowledge.admit(algebra["statement"], algebra["certificate"],
                                                     dependencies=deps)
        except ValueError:
            evidence["storage_unavailable"] = True
    return evidence


def discover_hybrid(knowledge, n, cnf, *, limit=MAX_CANDIDATES, persist=False):
    """Rank sparse parity objectives and evaluate them through the hybrid route."""
    _input(n, cnf)
    if type(limit) is not int or not 1 <= limit <= MAX_CANDIDATES:
        raise ValueError("candidate bound")
    if type(persist) is not bool:
        raise ValueError("persistence flag")
    report = recognize_affine(n, cnf)
    if not verify_correspondence(report):
        raise RuntimeError("correspondence replay failed")
    if report["status"] == "empty":
        return {"correspondence": report, "records": [], "stop_reason": "inconsistent_seed"}
    engine = SchemaOptimizer(knowledge, metacognition=True)
    goals = ({"variables": [f"x{i+1}" for i in vs], "rhs": rhs}
             for width in range(1, min(3, n) + 1)
             for vs in combinations(range(n), width) for rhs in (0, 1))
    candidates = list(islice(goals, limit + 1))
    records = [hybrid_prove(knowledge, n, cnf, g, persist=persist, optimizer=engine)
               for g in candidates[:limit]]
    return {"correspondence": report, "records": records,
            "truncated": len(candidates) > limit,
            "verified": sum(r["status"] == PROVED for r in records),
            "scope": "bounded parity conjectures from CNF; no mathematical novelty claim"}
