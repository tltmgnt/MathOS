"""Bounded wide GF(2) elimination and linear-size parity CNF compilation.

The versioned checker replays selected original rows and a consistency
witness, without invoking elimination or exhaustive truth-table search.
"""
import re

KIND = "wide-xor/v1"
MAX_VARIABLES = 256
MAX_AXIOMS = 512
MAX_TERMS = 4096
PROVED = "PROVED_FINITE_XOR_ENTAILMENT"
COUNTER = "COUNTERMODEL_FOUND"
INCONSISTENT = "INCONSISTENT_AXIOMS"


def normalize(raw):
    if type(raw) is not dict or set(raw) != {"id", "axioms", "conclusion"}:
        raise ValueError("wide XOR problem fields")
    if type(raw["id"]) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", raw["id"]):
        raise ValueError("problem identifier")
    if type(raw["axioms"]) is not list or not 1 <= len(raw["axioms"]) <= MAX_AXIOMS:
        raise ValueError("axiom bound")
    total = 0
    names = set()
    def equation(e):
        nonlocal total
        if (type(e) is not dict or set(e) != {"variables", "rhs"}
                or type(e["variables"]) is not list
                or type(e["rhs"]) is not int or e["rhs"] not in (0, 1)):
            raise ValueError("equation fields")
        total += len(e["variables"])
        if total > MAX_TERMS:
            raise ValueError("term bound")
        terms = set()
        for name in e["variables"]:
            if type(name) is not str or not re.fullmatch(r"[a-z][a-z0-9_]{0,19}", name):
                raise ValueError("variable name")
            terms.symmetric_difference_update((name,))
        names.update(terms)
        return {"variables": sorted(terms), "rhs": e["rhs"]}
    axioms = [equation(e) for e in raw["axioms"]]
    goal = equation(raw["conclusion"])
    if len(names) > MAX_VARIABLES:
        raise ValueError("variable bound")
    return {"id": "wide-query", "axioms": axioms, "conclusion": goal}


def _rows(p):
    names = sorted({v for e in p["axioms"] + [p["conclusion"]] for v in e["variables"]})
    index = {v: i for i, v in enumerate(names)}
    return [(sum(1 << index[v] for v in e["variables"]), e["rhs"])
            for e in p["axioms"] + [p["conclusion"]]], names


def _holds(row, model):
    return (row[0] & model).bit_count() % 2 == row[1]


def _model_valid(model, n, rows):
    return type(model) is int and 0 <= model < (1 << n) and all(_holds(r, model) for r in rows)


def _contradiction(rows, indices, required=None):
    if (type(indices) is not list or not 1 <= len(indices) <= len(rows)
            or any(type(i) is not int or not 0 <= i < len(rows) for i in indices)
            or len(set(indices)) != len(indices)
            or (required is not None and required not in indices)):
        return False
    mask = rhs = 0
    for i in indices:
        mask ^= rows[i][0]
        rhs ^= rows[i][1]
    return mask == 0 and rhs == 1


def verify_entailment(claim, cert):
    """Independent checker for the new registry version; no search."""
    try:
        p = normalize(claim)
        if p != claim or type(cert) is not dict or set(cert) != {"indices", "axiom_model"}:
            return False
        rows, names = _rows(p)
        axioms = rows[:-1]
        m, b = rows[-1]
        return (_model_valid(cert["axiom_model"], len(names), axioms)
                and _contradiction(axioms + [(m, b ^ 1)], cert["indices"], len(axioms)))
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return False


def verify_result(raw, result):
    try:
        p = normalize(raw)
        rows, names = _rows(p)
        status, cert = result["status"], result["certificate"]
        if type(cert) is not dict:
            return False
        if status == PROVED:
            return verify_entailment(p, cert)
        if status == INCONSISTENT:
            return set(cert) == {"indices"} and _contradiction(rows[:-1], cert["indices"])
        if status == COUNTER:
            return (set(cert) == {"model"} and _model_valid(cert["model"], len(names), rows[:-1])
                    and not _holds(rows[-1], cert["model"]))
        return False
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return False


def _insert(basis, row, support, meter):
    mask, bit = row
    while mask:
        pivot = mask.bit_length() - 1
        if pivot not in basis:
            basis[pivot] = (mask, bit, support)
            return None
        m, b, s = basis[pivot]
        mask ^= m
        bit ^= b
        support ^= s
        meter[0] += 1
    return support if bit else None


def _assignment(basis):
    # Each highest pivot depends only on lower bits; set free bits to zero.
    model = 0
    for pivot, (mask, bit, _) in sorted(basis.items()):
        if (mask & model).bit_count() % 2 != bit:
            model |= 1 << pivot
    return model


class WideSession:
    """Reuse one elimination basis across goals over the declared universe."""
    def __init__(self, raw):
        p = normalize(raw)
        rows, names = _rows(p)
        self.axioms = p["axioms"]
        self.names = tuple(names)
        self.basis, meter = {}, [0]
        self.contradiction = None
        for i, row in enumerate(rows[:-1]):
            bad = _insert(self.basis, row, 1 << i, meter)
            if bad is not None:
                self.contradiction = bad
                break
        self.setup_row_xors = meter[0]
        self.witness = _assignment(self.basis) if self.contradiction is None else None

    def prove(self, goal):
        p = normalize({"id": "wide-query", "axioms": self.axioms, "conclusion": goal})
        rows, names = _rows(p)
        if not set(names) <= set(self.names):
            raise ValueError("goal outside declared session universe")
        index = {v: i for i, v in enumerate(self.names)}
        mask = sum(1 << index[v] for v in p["conclusion"]["variables"])
        bit = p["conclusion"]["rhs"]
        meter = [0]
        def indices(s):
            return [i for i in range(len(rows)) if s & (1 << i)]
        def project(model):
            return sum(((model >> index[v]) & 1) << i for i, v in enumerate(names))
        if self.contradiction is not None:
            status, cert = INCONSISTENT, {"indices": indices(self.contradiction)}
        else:
            basis = dict(self.basis)
            bad = _insert(basis, (mask, bit ^ 1), 1 << (len(rows)-1), meter)
            if bad is not None:
                status, cert = PROVED, {"indices": indices(bad), "axiom_model": project(self.witness)}
            else:
                status, cert = COUNTER, {"model": project(_assignment(basis))}
        r = {"status": status, "certificate": cert, "row_xors": meter[0],
             "variables": len(names), "novelty_established": False}
        if not verify_result(p, r):
            raise RuntimeError("wide XOR replay failed")
        return r


def solve(raw):
    """Eliminate axioms once, then insert the negated goal and back-substitute."""
    p = normalize(raw)
    session = WideSession(p)
    result = session.prove(p["conclusion"])
    return {**result, "row_xors": result["row_xors"] + session.setup_row_xors}


def compile_cnf(raw):
    """Linear-size definitional encoding of axioms AND negated goal.

    Every prefix XOR gate has four clauses, and each nonempty equation
    asserts its output with one unit. Auxiliaries are fresh and deterministic.
    """
    p = normalize(raw)
    _, names = _rows(p)
    mapping = {v: i+1 for i, v in enumerate(names)}
    next_var = len(names) + 1
    cnf, gates = [], []
    equations = p["axioms"] + [{**p["conclusion"], "rhs": p["conclusion"]["rhs"] ^ 1}]
    for eq in equations:
        vs = [mapping[v] for v in eq["variables"]]
        if not vs:
            if eq["rhs"]:
                cnf.append([])
            continue
        a = vs[0]
        for b in vs[1:]:
            z = next_var
            next_var += 1
            cnf.extend([[a, b, -z], [-a, -b, -z], [a, -b, z], [-a, b, z]])
            gates.append([a, b, z])
            a = z
        cnf.append([a if eq["rhs"] else -a])
    return {"variable_map": mapping, "gates": gates, "cnf": cnf,
            "variables": next_var - 1}


def extend_model(compiled, model):
    """Unique auxiliary extension in gate creation order."""
    values = {i: (model >> (i-1)) & 1 for i in compiled["variable_map"].values()}
    for a, b, z in compiled["gates"]:
        values[z] = values[a] ^ values[b]
    return [i if values[i] else -i for i in sorted(values)]
