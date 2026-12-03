"""Wide parity research route with optional independently checked SAT evidence."""
import json
from itertools import islice

from remetheon.memory.registry import RUP, encode
from remetheon.memory.store import _h
from remetheon.memory.wide_xor import (
    KIND, PROVED, COUNTER, INCONSISTENT, normalize, solve, WideSession,
    compile_cnf, extend_model, verify_result,
)
from remetheon.verify.bounded_dpll import bounded_rup, MAX_VISITS, MAX_ADDITIONS, MAX_DEPTH

MAX_QUERIES = 64


def verify_bridge(registry, report):
    """Replay the wide result, deterministic encoding and any SAT certificate."""
    try:
        if type(report) is not dict or report.get("version") != "wide-xor-cnf/v1":
            return False
        p = normalize(json.loads(report["source_statement"])["claim"])
        if report["source_statement"] != encode(KIND, p):
            return False
        result = report["algebra"]
        if not verify_result(p, result):
            return False
        compiled = compile_cnf(p)
        if report["compilation"] != compiled:
            return False
        decision = "sat" if result["status"] == COUNTER else "unsat"
        if report["target_statement"] != encode(RUP, {"cnf": compiled["cnf"], "decision": decision}):
            return False
        source_id, target_id = report.get("source_id"), report.get("target_id")
        if source_id is not None and (result["status"] != PROVED or source_id != _h(report["source_statement"])):
            return False
        if target_id is not None and target_id != _h(report["target_statement"]):
            return False
        sat = report["sat"]
        if sat["status"] != "verified":
            return (decision == "unsat" and sat["status"] in
                    ("budget_exhausted", "reference_replay_unavailable")
                    and sat["certificate"] is None and target_id is None)
        cert = sat["certificate"]
        if decision == "sat" and cert != {"model": extend_model(compiled, result["certificate"]["model"])}:
            return False
        return registry.verify(report["target_statement"], cert)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
        return False


def wide_bridge(knowledge, raw, *, persist=False, max_visits=MAX_VISITS,
                max_additions=MAX_ADDITIONS, max_depth=MAX_DEPTH, session=None):
    """Verify the algebraic result even if bounded SAT proof search exhausts."""
    if type(persist) is not bool:
        raise ValueError("persistence flag")
    for v, cap in ((max_visits, MAX_VISITS), (max_additions, MAX_ADDITIONS), (max_depth, MAX_DEPTH)):
        if type(v) is not int or not 1 <= v <= cap:
            raise ValueError("proof search budget")
    p = normalize(raw)
    if session is not None and (not isinstance(session, WideSession) or session.axioms != p["axioms"]):
        raise ValueError("session axiom mismatch")
    result = solve(p) if session is None else session.prove(p["conclusion"])
    compiled = compile_cnf(p)
    if result["status"] == COUNTER:
        decision = "sat"
        sat = {"status": "verified", "certificate": {"model": extend_model(
            compiled, result["certificate"]["model"])}, "visits": 0, "additions": 0}
    else:
        decision = "unsat"
        attempt = bounded_rup(compiled["cnf"], max_visits=max_visits,
                              max_additions=max_additions, max_depth=max_depth)
        if attempt["status"] == "satisfiable_branch":
            raise RuntimeError("SAT search contradicts verified algebraic result")
        sat = {"status": attempt["status"], "certificate": (
            {"proof": attempt["proof"]} if attempt["status"] == "verified" else None),
            "visits": attempt["visits"], "additions": attempt["additions"]}
    report = {"version": "wide-xor-cnf/v1", "source_statement": encode(KIND, p),
              "algebra": result, "compilation": compiled,
              "target_statement": encode(RUP, {"cnf": compiled["cnf"], "decision": decision}),
              "sat": sat, "source_id": None, "target_id": None}
    if not verify_bridge(knowledge.registry, report):
        raise RuntimeError("wide bridge replay failed")
    if persist:
        try:
            if result["status"] == PROVED:
                report["source_id"] = knowledge.admit(report["source_statement"], result["certificate"])
            if sat["status"] == "verified":
                deps = (report["source_id"],) if report["source_id"] is not None else ()
                report["target_id"] = knowledge.admit(report["target_statement"], sat["certificate"],
                                                      dependencies=deps)
        except ValueError:
            report["storage_unavailable"] = True
    return report


def research_batch(knowledge, raw, goals, *, max_visits=MAX_VISITS):
    """Reuse algebra basis for explicitly supplied goals; no implicit admission."""
    p = normalize(raw)
    batch = list(islice(goals, MAX_QUERIES + 1))
    if not 1 <= len(batch) <= MAX_QUERIES:
        raise ValueError("query count")
    session = WideSession(p)
    records = []
    for goal in batch:
        query = {**p, "conclusion": goal}
        records.append(wide_bridge(knowledge, query, max_visits=max_visits, session=session))
    return {"records": records, "setup_row_xors": session.setup_row_xors,
            "query_row_xors": sum(r["algebra"]["row_xors"] for r in records),
            "sat_verified": sum(r["sat"]["status"] == "verified" for r in records),
            "scope": "fixed-universe incremental algebra; SAT search resets per goal"}
