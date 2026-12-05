"""Symbolic affine recognition with certificates, no model-set enumeration."""
from remetheon.memory.open_research import (
    cnf, solve_sat, verify_sat, solve_linear, verify_linear, parity_cnf,
    _checked_sat, _satisfies,
)


def _bits(values):
    return sum(1 << (v - 1) for v in values)


def _vars(mask):
    while mask:
        b = mask & -mask
        yield b.bit_length()
        mask ^= b


def _normals(n, points):
    anchor = points[0]
    pivots = {}
    for point in points[1:]:
        d = point ^ anchor
        while d:
            p = d.bit_length() - 1
            if p not in pivots:
                pivots[p] = d
                break
            d ^= pivots[p]
    result = []
    for free in range(n):
        if free in pivots:
            continue
        m = 1 << free
        for p, d in sorted(pivots.items()):
            if (d & m).bit_count() % 2:
                m |= 1 << p
        result.append((m, (m & anchor).bit_count() % 2))
    return result


def _outside_query(n, f, row):
    mask, rhs = row
    k, neg = parity_cnf(n, _vars(mask), 1 - rhs)
    return k, f + tuple(neg)


def _clause_rows(rows, clause):
    return rows + [(1 << (abs(x) - 1), int(x < 0)) for x in clause]


def recognize(n, clauses, *, solver=solve_sat):
    f = cnf(n, clauses)
    seed = _checked_sat(n, f, solver)
    if seed["status"] == "unsat":
        return {"status": "empty", "proof": seed}
    points = [_bits(seed["true"])]
    while True:
        rows = _normals(n, points)
        forward = []
        for row in rows:
            k, query = _outside_query(n, f, row)
            proof = _checked_sat(k, query, solver)
            if proof["status"] == "sat":
                points.append(_bits(v for v in proof["true"] if v <= n))
                break
            forward.append(proof)
        else:
            backward = []
            for clause in f:
                query = _clause_rows(rows, clause)
                proof = solve_linear(n, query)
                if not verify_linear(n, query, proof):
                    raise RuntimeError("linear replay failed")
                if proof["status"] == "sat":
                    return {"status": "nonaffine", "points": points,
                            "outside": proof["model"]}
                backward.append(proof)
            return {"status": "affine", "points": points, "rows": [list(r) for r in rows],
                    "forward": forward, "backward": backward}


def verify_recognition(n, clauses, evidence):
    try:
        f = cnf(n, clauses)
        status = evidence["status"]
        if status == "empty":
            return (set(evidence) == {"status", "proof"} and
                    evidence["proof"]["status"] == "unsat" and
                    verify_sat(n, f, evidence["proof"]))
        points = evidence["points"]
        if (type(points) is not list or not points or
                any(type(p) is not int or p < 0 or p.bit_length() > n or
                    not _satisfies(f, set(_vars(p))) for p in points)):
            return False
        rows = _normals(n, points)
        if status == "nonaffine":
            outside = evidence["outside"]
            return (set(evidence) == {"status", "points", "outside"} and
                    verify_linear(n, rows, {"status": "sat", "model": outside}) and
                    not _satisfies(f, set(_vars(outside))))
        if status != "affine" or set(evidence) != {
                "status", "points", "rows", "forward", "backward"}:
            return False
        if evidence["rows"] != [list(r) for r in rows]:
            return False
        forward, backward = evidence["forward"], evidence["backward"]
        if len(forward) != len(rows) or len(backward) != len(f):
            return False
        for row, proof in zip(rows, forward):
            k, query = _outside_query(n, f, row)
            if proof["status"] != "unsat" or not verify_sat(k, query, proof):
                return False
        for clause, proof in zip(f, backward):
            if proof["status"] != "unsat" or not verify_linear(
                    n, _clause_rows(rows, clause), proof):
                return False
        return True
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        return False
