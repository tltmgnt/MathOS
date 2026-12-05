"""Independent bounded RUP replay for retained Glucose4 fallback evidence."""
from collections import defaultdict, deque

MAX_WORK = 100_000_000
MAX_PROOF_BYTES = 4_000_000
MAX_LINES = 40_000


class ReplayLimit(RuntimeError):
    pass


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(n, clauses, lines, *, max_work=MAX_WORK):
    """Ignore deletion hints; every added clause must follow by unit conflict.

    Fresh incidence/counter propagation for each RUP obligation. No solver,
    benchmark verifier, production RUP function or trusted proof verdict.
    """
    require(type(n) is int and 0 <= n <= 512, "variable bound")
    require(type(clauses) is list and len(clauses) <= 20_000, "formula bound")
    require(type(lines) is list and len(lines) <= MAX_LINES and
            all(type(line) is str for line in lines), "proof line bound")
    require(sum(len(line.encode('utf-8')) + 1 for line in lines) <= MAX_PROOF_BYTES,
            "proof byte bound")
    require(type(max_work) is int and 1 <= max_work <= MAX_WORK, "work bound")
    work = 0
    known = []
    incidence = defaultdict(list)
    units = []
    empty = False
    added = deleted = checks = 0

    def tick(amount=1):
        nonlocal work
        work += amount
        if work > max_work:
            raise ReplayLimit("independent RUP work limit")

    def normalize(row):
        require(type(row) is list and all(type(x) is int and 1 <= abs(x) <= n for x in row),
                "literal range")
        tick(1+len(row))
        return tuple(dict.fromkeys(row))

    def insert(row):
        nonlocal empty
        index = len(known)
        known.append(row)
        if not row:
            empty = True
        if len(row) == 1:
            units.append(row[0])
        for lit in row:
            incidence[lit].append(index)
        tick(1+len(row))

    def conflict(assumptions):
        nonlocal checks
        checks += 1
        tick(1+len(known)+len(units)+len(assumptions))
        if empty:
            return True
        assigned = set()
        queue = deque([*units, *assumptions])
        remaining = [len(row) for row in known]
        while queue:
            lit = queue.popleft()
            tick()
            if -lit in assigned:
                return True
            if lit in assigned:
                continue
            assigned.add(lit)
            for i in incidence[-lit]:
                tick()
                remaining[i] -= 1
                if remaining[i] == 0:
                    return True
                if remaining[i] == 1:
                    tick(len(known[i]))
                    other = next(x for x in known[i] if -x not in assigned)
                    if other not in assigned:
                        queue.append(other)
        return False

    require(sum(len(row) for row in clauses) <= 200_000, "formula literal bound")
    for row in clauses:
        insert(normalize(row))
    for line in lines:
        fields = line.split()
        require(bool(fields), "empty proof line")
        deletion = fields[0] == 'd'
        if deletion:
            fields = fields[1:]
        require(bool(fields) and fields[-1] == '0', "missing terminator")
        row = normalize([int(x) for x in fields[:-1]])
        if deletion:
            deleted += 1
            continue
        require(conflict([-x for x in row]), "non-RUP addition")
        insert(row)
        added += 1
    implicit = not empty
    if implicit:
        require(conflict([]), "no final contradiction")
    return {"verified": True, "additions": added, "deletions_ignored": deleted,
            "rup_checks": checks, "implicit_empty": implicit, "work_units": work}
