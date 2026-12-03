"""Open-ended symbolic Boolean research (v2).

No fixed size, depth, candidate or byte limits. Finite resources and worst-case
exponential SAT search remain. v1 APIs and immutable records are unchanged.
Certificates are data, not trusted solver output.
"""
from itertools import combinations


def cnf(n, clauses):
    if type(n) is not int or n < 0 or not isinstance(clauses, (tuple, list)):
        raise ValueError("invalid CNF")
    result = []
    for c in clauses:
        if not isinstance(c, (tuple, list)) or any(
            type(x) is not int or not 0 < abs(x) <= n for x in c
        ):
            raise ValueError("invalid clause")
        result.append(tuple(dict.fromkeys(c)))
    return tuple(result)


def _propagate(clauses, assumptions):
    """Unit propagation; None denotes a conflict."""
    a = {}
    for lit in assumptions:
        if abs(lit) in a and a[abs(lit)] != (lit > 0):
            return None
        a[abs(lit)] = lit > 0
    while True:
        changed = False
        for c in clauses:
            if any(a.get(abs(x)) == (x > 0) for x in c):
                continue
            free = [x for x in c if abs(x) not in a]
            if not free:
                return None
            if len(free) == 1:
                x = free[0]
                a[abs(x)] = x > 0
                changed = True
        if not changed:
            return a


def _satisfies(clauses, true_variables):
    return all(any((abs(x) in true_variables) == (x > 0) for x in c)
               for c in clauses)


def solve_sat(n, clauses):
    """Iterative DPLL with unit propagation and independently replayable RUP.

    The reference solver has no fixed variable cap. It is not a CDCL solver
    and makes no polynomial-time claim. The checker accepts RUP evidence
    from other solvers as well.
    """
    formula = cnf(n, clauses)
    proof = []
    stack = [((), False)]
    while stack:
        prefix, expanded = stack.pop()
        blocking = tuple(-x for x in prefix)
        if expanded:
            proof.append(blocking)
            continue
        a = _propagate(formula, prefix)
        if a is None:
            proof.append(blocking)
            continue
        remaining = next((c for c in formula
                          if not any(a.get(abs(x)) == (x > 0) for x in c)), None)
        if remaining is None:
            return {"status": "sat", "true": sorted(k for k, v in a.items() if v)}
        v = next(abs(x) for x in remaining if abs(x) not in a)
        stack.extend([(prefix, True), (prefix + (-v,), False),
                      (prefix + (v,), False)])
    return {"status": "unsat", "rup": [list(c) for c in proof]}


def verify_sat(n, clauses, evidence):
    """Check a total assignment (omitted variables false) or RUP refutation."""
    try:
        f = list(cnf(n, clauses))
        if evidence["status"] == "sat" and set(evidence) == {"status", "true"}:
            values = evidence["true"]
            if type(values) is not list or any(type(v) is not int or not 1 <= v <= n
                                               for v in values):
                return False
            return len(set(values)) == len(values) and _satisfies(f, set(values))
        if evidence["status"] != "unsat" or set(evidence) != {"status", "rup"}:
            return False
        proof = cnf(n, evidence["rup"])
        if not proof or proof[-1] != ():
            return False
        for c in proof:
            if _propagate(f, (-x for x in c)) is not None:
                return False
            f.append(c)
        return True
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def _checked_sat(n, clauses, solver):
    result = solver(n, clauses)
    if not verify_sat(n, clauses, result):
        raise ValueError("solver supplied invalid evidence")
    return result


def _rows(n, rows):
    if type(n) is not int or n < 0:
        raise ValueError("invalid dimension")
    result = []
    for mask, rhs in rows:
        if (type(mask) is not int or mask < 0 or mask.bit_length() > n
                or type(rhs) is not int or rhs not in (0, 1)):
            raise ValueError("invalid GF(2) row")
        result.append((mask, rhs))
    return result


def solve_linear(n, rows):
    """Gaussian elimination over GF(2), carrying original-row provenance."""
    rows = _rows(n, rows)
    pivots = {}
    for i, (mask, rhs) in enumerate(rows):
        support = 1 << i
        while mask:
            p = mask.bit_length() - 1
            if p not in pivots:
                pivots[p] = (mask, rhs, support)
                break
            m, b, s = pivots[p]
            mask, rhs, support = mask ^ m, rhs ^ b, support ^ s
        if not mask and rhs:
            return {"status": "unsat", "support": [j for j in range(i + 1)
                                                    if support >> j & 1]}
    model = 0
    for p, (mask, rhs, _) in sorted(pivots.items()):
        if (mask & model).bit_count() % 2 != rhs:
            model |= 1 << p
    return {"status": "sat", "model": model}


def verify_linear(n, rows, evidence):
    try:
        rows = _rows(n, rows)
        if evidence["status"] == "sat" and set(evidence) == {"status", "model"}:
            a = evidence["model"]
            return (type(a) is int and a >= 0 and a.bit_length() <= n
                    and all((m & a).bit_count() % 2 == b for m, b in rows))
        if evidence["status"] != "unsat" or set(evidence) != {"status", "support"}:
            return False
        s = evidence["support"]
        if (type(s) is not list or any(type(i) is not int or not 0 <= i < len(rows)
                                      for i in s) or len(s) != len(set(s))):
            return False
        mask = rhs = 0
        for i in s:
            m, b = rows[i]
            mask, rhs = mask ^ m, rhs ^ b
        return (mask, rhs) == (0, 1)
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def parity_cnf(n, variables, rhs):
    """Linear-size encoding with existentially quantified fresh XOR gates.

    Returns extended variable count and clauses; projection onto the original
    variables is exactly the specified parity condition.
    """
    if type(n) is not int or n < 0 or type(rhs) is not int or rhs not in (0, 1):
        raise ValueError("invalid parity")
    vs = list(variables)
    if any(type(v) is not int or not 1 <= v <= n for v in vs):
        raise ValueError("invalid parity variable")
    odd = set()
    for v in vs:
        odd.symmetric_difference_update((v,))
    vs = sorted(odd)
    if not vs:
        return n, [()] if rhs else []
    a = vs[0]
    result = []
    for b in vs[1:]:
        n += 1
        z = n
        result.extend([(a, b, -z), (a, -b, z), (-a, b, z), (-a, -b, -z)])
        a = z
    result.append((a if rhs else -a,))
    return n, result


def prove_parity(n, clauses, variables, rhs, *, solver=solve_sat):
    f = cnf(n, clauses)
    variables = list(variables)
    k, neg = parity_cnf(n, variables, 1 - rhs)
    base = _checked_sat(n, f, solver)
    decision = _checked_sat(k, f + tuple(neg), solver)
    status = ("inconsistent" if base["status"] == "unsat" else
              "proved" if decision["status"] == "unsat" else "countermodel")
    result = {"base": base, "negated": decision, "status": status}
    if not verify_parity(n, f, variables, rhs, result):
        raise RuntimeError("parity replay failed")
    return result


def verify_parity(n, clauses, variables, rhs, evidence):
    try:
        if type(rhs) is not int or rhs not in (0, 1):
            return False
        f = cnf(n, clauses)
        k, neg = parity_cnf(n, variables, 1 - rhs)
        if set(evidence) != {"base", "negated", "status"}:
            return False
        base, decision = evidence["base"], evidence["negated"]
        if not verify_sat(n, f, base) or not verify_sat(k, f + tuple(neg), decision):
            return False
        if base["status"] == "unsat":
            return decision["status"] == "unsat" and evidence["status"] == "inconsistent"
        return evidence["status"] == ("proved" if decision["status"] == "unsat"
                                      else "countermodel")
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def prove_equivalence(n, before, after, *, solver=solve_sat):
    """Prove mutual entailment clause-by-clause, without enumerating models."""
    a, b = cnf(n, before), cnf(n, after)
    def direction(source, target):
        certs = []
        for clause in target:
            query = source + tuple((-x,) for x in clause)
            result = _checked_sat(n, query, solver)
            if result["status"] != "unsat":
                raise ValueError("formulas not equivalent")
            certs.append(result)
        return certs
    return {"forward": direction(a, b), "backward": direction(b, a)}


def verify_equivalence(n, before, after, evidence):
    try:
        a, b = cnf(n, before), cnf(n, after)
        if set(evidence) != {"forward", "backward"}:
            return False
        for source, target, certs in ((a, b, evidence["forward"]),
                                      (b, a, evidence["backward"])):
            if type(certs) is not list or len(certs) != len(target):
                return False
            for c, cert in zip(target, certs):
                if cert.get("status") != "unsat" or not verify_sat(
                        n, source + tuple((-x,) for x in c), cert):
                    return False
        return True
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def verify_chain(n, start, edges, end):
    """Replay any finite iterable of certified edges, including streamed ones."""
    try:
        current = cnf(n, start)
        for edge in edges:
            if set(edge) != {"before", "after", "evidence"}:
                return False
            before, after = cnf(n, edge["before"]), cnf(n, edge["after"])
            if before != current or not verify_equivalence(n, before, after, edge["evidence"]):
                return False
            current = after
        return current == cnf(n, end)
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def parity_objectives(n):
    """Lazy exhaustive coverage of all nonempty parity supports."""
    if type(n) is not int or n < 0:
        raise ValueError("invalid dimension")
    for width in range(1, n + 1):
        for variables in combinations(range(1, n + 1), width):
            for rhs in (0, 1):
                yield variables, rhs


def normalize(n, clauses):
    """Canonical duplicate/tautology removal, preserving the shared universe."""
    return tuple(sorted({tuple(sorted(c)) for c in cnf(n, clauses)
                         if not any(-x in c for x in c)}))


def export_bundle(n, start, transformations, variables, rhs, *, solver=solve_sat):
    """Compose arbitrary caller-proposed CNFs and certify the endpoint goal.

    The portable bundle uses only JSON-compatible data. A failed candidate
    transformation cannot enter the bundle.
    """
    start = current = cnf(n, start)
    edges = []
    for candidate in transformations:
        after = cnf(n, candidate)
        edges.append({"before": current, "after": after,
                      "evidence": prove_equivalence(n, current, after, solver=solver)})
        current = after
    variables = list(variables)
    return {"version": "open-research/v2", "n": n, "start": start, "edges": edges,
            "end": current, "variables": variables, "rhs": rhs,
            "endpoint": prove_parity(n, current, variables, rhs, solver=solver)}


def verify_bundle(bundle):
    """Verify original-seed status by equivalence and endpoint certificate."""
    try:
        if set(bundle) != {"version", "n", "start", "edges", "end",
                          "variables", "rhs", "endpoint"}:
            return False
        if bundle["version"] != "open-research/v2":
            return False
        n, start, end = bundle["n"], bundle["start"], bundle["end"]
        return (verify_chain(n, start, bundle["edges"], end) and
                verify_parity(n, end, bundle["variables"], bundle["rhs"],
                              bundle["endpoint"]))
    except (ValueError, TypeError, KeyError, AttributeError):
        return False
