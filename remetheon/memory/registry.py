"""Versioned, statement-bound checkers for the scoped knowledge layer."""
import json
from remetheon.verify.rup import check_refutation, check_model
from remetheon.research.pnp_bounded_matching import Limit, Meter, check, normalize
from remetheon.research.pnp_hall_witness_memory import guards
from remetheonx import autonomy
from remetheon.memory.wide_xor import KIND as WIDE_XOR, verify_entailment as _wide_xor

MAX_STATEMENT = 4_000_000
RUP = "rup/v1"
HALL = "hall-guards/v1"
XOR = "finite-xor/v1"
LEAN = "lean-registered/v1"


def encode(kind, claim):
    return json.dumps({"kind": kind, "claim": claim}, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def xor_problem(raw):
    problem = autonomy.validate_problem(raw)
    # Keep axiom order: certificate indices refer to it. Ignore display ID.
    problem["id"] = "memory-query"
    return problem


def hall_claim(n, clauses):
    b = Meter(2_000_000, 15)
    return {"n": n, "guards": sorted(sorted(q) for q in normalize(n, clauses, b))}


def _rup(claim, cert):
    if set(claim) != {"cnf", "decision"} or type(claim["cnf"]) is not list:
        return False
    cnf = claim["cnf"]
    if any(type(c) is not list for c in cnf):
        return False
    if claim["decision"] == "unsat" and set(cert) == {"proof"}:
        if type(cert["proof"]) is not list or any(type(c) is not list for c in cert["proof"]):
            return False
        return check_refutation(cnf, cert["proof"])
    if claim["decision"] == "sat" and set(cert) == {"model"}:
        return type(cert["model"]) is list and check_model(cnf, cert["model"])
    return False


def _hall(claim, cert):
    if set(claim) != {"n", "guards"} or cert.get("decision") != "unsat":
        return False
    n, clauses = claim["n"], claim["guards"]
    if type(n) is not int or not 1 <= n <= 512:
        return False
    if encode(HALL, claim) != encode(HALL, hall_claim(n, clauses)):
        return False
    b = Meter(2_000_000, 15)
    return (check(n, clauses, cert, b) is True
            and {abs(x) for g in cert["groups"] for x in g} == set(range(1, n + 1))
            and normalize(n, clauses, b) == guards(cert, b))


def _xor(claim, cert):
    if set(cert) != {"indices", "axiom_model"}:
        return False
    problem = xor_problem(claim)
    if encode(XOR, claim) != encode(XOR, problem):
        return False
    rows, names = autonomy._rows(problem)
    witness = cert["axiom_model"]
    if type(witness) is not int or not 0 <= witness < (1 << len(names)):
        return False
    if not all(autonomy._holds(row, witness) for row in rows):
        return False
    expanded, _ = autonomy._rows(problem, negate=True)
    return autonomy.check_certificate(expanded, cert["indices"], required_index=len(rows))


class CheckerRegistry:
    """Only code-defined checker versions are trusted; no dynamic loading."""
    def __init__(self):
        from remetheon.memory.lean_bridge import verify_registered
        self._checkers = {RUP: _rup, HALL: _hall, XOR: _xor, LEAN: verify_registered, WIDE_XOR: _wide_xor}

    def kind(self, statement):
        if type(statement) is not str or len(statement) > MAX_STATEMENT:
            raise ValueError("statement size or type")
        data = json.loads(statement)
        if type(data) is not dict or set(data) != {"kind", "claim"}:
            raise ValueError("statement envelope")
        kind = data["kind"]
        if type(kind) is not str or kind not in self._checkers or type(data["claim"]) is not dict:
            raise ValueError("unknown checker or invalid claim")
        if encode(kind, data["claim"]) != statement:
            raise ValueError("noncanonical statement")
        return kind

    def verify(self, statement, certificate):
        try:
            kind = self.kind(statement)
            return type(certificate) is dict and self._checkers[kind](
                json.loads(statement)["claim"], certificate) is True
        except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError, Limit):
            return False
