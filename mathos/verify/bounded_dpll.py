"""Bounded proof-producing DPLL with a reusable clause database.

Each conflicting decision prefix is emitted as a RUP blocking clause.
Completed child clauses justify the parent. The independent reference
checker, not this search implementation, decides certificate validity.
"""
from mathos.verify.rup import check_refutation, check_model, CheckError

MAX_VISITS = 2_000_000
MAX_ADDITIONS = 2048
MAX_DEPTH = 64


class Exhausted(Exception):
    pass


def bounded_rup(cnf, *, max_visits=MAX_VISITS, max_additions=MAX_ADDITIONS,
                max_depth=MAX_DEPTH):
    """Attempt an UNSAT certificate; exhaustion is not a SAT/UNSAT decision."""
    for value, maximum in ((max_visits, MAX_VISITS), (max_additions, MAX_ADDITIONS),
                           (max_depth, MAX_DEPTH)):
        if type(value) is not int or not 1 <= value <= maximum:
            raise ValueError("proof search budget")
    db = []
    visits = 0
    proof = []
    def tick(amount=1):
        nonlocal visits
        if visits + amount > max_visits:
            raise Exhausted
        visits += amount

    def propagate(assignment):
        while True:
            changed = False
            unresolved = None
            for clause in db:
                tick(1 + len(clause))
                pending = []
                sat = False
                for lit in clause:
                    value = assignment.get(abs(lit))
                    if value is None:
                        pending.append(lit)
                    elif value == (lit > 0):
                        sat = True
                        break
                if sat:
                    continue
                if not pending:
                    return "conflict", None
                if len(pending) == 1:
                    lit = pending[0]
                    assignment[abs(lit)] = lit > 0
                    changed = True
                elif unresolved is None or len(pending) < len(unresolved):
                    unresolved = pending
            if changed:
                continue
            return ("sat", None) if unresolved is None else ("branch", abs(unresolved[0]))

    def block(decisions):
        if len(proof) >= max_additions:
            raise Exhausted
        clause = [-lit for lit in decisions]
        tick(1 + len(clause))
        proof.append(clause)
        db.append(clause)

    def search(decisions):
        assignment = {abs(lit): lit > 0 for lit in decisions}
        status, variable = propagate(assignment)
        if status == "conflict":
            block(decisions)
            return True
        if status == "sat":
            return False
        if len(decisions) >= max_depth:
            raise Exhausted
        if not search(decisions + [variable]):
            return False
        if not search(decisions + [-variable]):
            return False
        block(decisions)
        return True

    try:
        if type(cnf) is not list:
            raise ValueError("CNF must be a list")
        for clause in cnf:
            if type(clause) is not list or any(
                    type(lit) is not int or not 0 < abs(lit) <= 100000 for lit in clause):
                raise ValueError("invalid CNF clause")
            tick(1 + len(clause))
            db.append(list(dict.fromkeys(clause)))
        if not search([]):
            return {"status": "satisfiable_branch", "proof": None, "visits": visits,
                    "additions": len(proof)}
        try:
            checked = check_refutation(cnf, proof)
        except CheckError:
            checked = False
        if not checked:
            return {"status": "reference_replay_unavailable", "proof": None,
                    "visits": visits, "additions": len(proof)}
        return {"status": "verified", "proof": proof, "visits": visits,
                "additions": len(proof)}
    except Exhausted:
        return {"status": "budget_exhausted", "proof": None, "visits": visits,
                "additions": len(proof)}
