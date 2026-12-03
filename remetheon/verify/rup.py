"""Solver-independent full-scan RUP and SAT certificate reference checker.

Strict DIMACS subset; no solver state or indexing. Budget counts clause and
literal visits, including input ingestion. Resource exhaustion raises CheckError.
"""
from typing import Iterable, Sequence


class CheckError(ValueError):
    pass


def parse_dimacs(text: str, max_vars: int = 100_000, max_clauses: int = 1_000_000):
    if len(text) > 32_000_000:
        raise CheckError("DIMACS text limit exceeded")
    clauses, cur, header = [], [], None
    literals = 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue
        parts = line.split()
        if parts[0] == "p":
            if header is not None or len(parts) != 4 or parts[1] != "cnf":
                raise CheckError("bad header")
            try:
                n, count = map(int, parts[2:])
            except ValueError as exc:
                raise CheckError("bad header counts") from exc
            if not 0 <= n <= max_vars or not 0 <= count <= max_clauses:
                raise CheckError("header counts out of range")
            header = n, count
            continue
        if header is None:
            raise CheckError("missing header")
        for tok in parts:
            try:
                x = int(tok)
            except ValueError as exc:
                raise CheckError("bad literal token") from exc
            if x == 0:
                clauses.append(cur)
                cur = []
                if len(clauses) > header[1]:
                    raise CheckError("too many clauses")
            else:
                literals += 1
                if abs(x) > header[0] or literals > 5_000_000:
                    raise CheckError("literal limit exceeded")
                cur.append(x)
    if header is None or cur or len(clauses) != header[1]:
        raise CheckError("missing header, terminator or clause count mismatch")
    return header[0], clauses


def _tick(budget):
    budget[0] -= 1
    if budget[0] < 0:
        raise CheckError("step budget exceeded")


def _clause(raw, budget):
    _tick(budget)
    result = []
    seen = set()
    for x in raw:
        _tick(budget)
        if type(x) is not int or not 0 < abs(x) <= 100_000:
            raise CheckError("invalid literal")
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result


def _propagate(clauses, assign, budget):
    changed = True
    while changed:
        changed = False
        for clause in clauses:
            _tick(budget)
            unassigned, count, sat = None, 0, False
            for x in clause:
                _tick(budget)
                value = assign.get(abs(x))
                if value is None:
                    unassigned, count = x, count + 1
                elif value == (x > 0):
                    sat = True
                    break
            if sat:
                continue
            if count == 0:
                return True
            if count == 1:
                assign[abs(unassigned)] = unassigned > 0
                changed = True
    return False


def check_refutation(cnf: Iterable[Sequence[int]], proof: Iterable[Sequence[int]],
                     max_steps: int = 50_000_000) -> bool:
    """Every addition must be RUP; exactly the final addition must be empty."""
    budget = [max_steps]
    db = [_clause(c, budget) for c in cnf]
    variables = {abs(x) for c in db for x in c}
    saw_empty = False
    for raw in proof:
        if saw_empty:
            return False
        lemma = _clause(raw, budget)
        assign = {}
        for x in lemma:
            _tick(budget)
            if abs(x) not in variables or assign.get(abs(x)) == (x > 0):
                return False
            assign[abs(x)] = x < 0
        if not _propagate(db, assign, budget):
            return False
        db.append(lemma)
        saw_empty = not lemma
    return saw_empty


def check_model(cnf: Iterable[Sequence[int]], model: Iterable[int],
                max_steps: int = 50_000_000) -> bool:
    """A consistent partial assignment is sufficient if it satisfies every clause."""
    budget = [max_steps]
    assignment = {}
    for x in model:
        _tick(budget)
        if type(x) is not int or not 0 < abs(x) <= 100_000:
            return False
        if abs(x) in assignment and assignment[abs(x)] != (x > 0):
            return False
        assignment[abs(x)] = x > 0
    satisfied = True
    for raw in cnf:
        clause = _clause(raw, budget)
        if not any(assignment.get(abs(x)) == (x > 0) for x in clause):
            satisfied = False
    return satisfied
