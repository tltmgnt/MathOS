"""Typed views and checked transformations across existing MathOS domains.

The registry remains the authority for proofs. Types distinguish propositions
from decision certificates and opaque registered Lean declarations; no text
matching is treated as a cross-domain mathematical equivalence.
"""
import json
from dataclasses import dataclass
from itertools import islice, product

from remetheon.memory.registry import RUP, HALL, XOR, LEAN, encode, xor_problem
from remetheon.memory.store import _h
from remetheon.memory.wide_xor import KIND as WIDE_XOR, normalize as wide_normalize
from remetheon.memory.xor_transfer import PROVED
from remetheonx import autonomy

MAX_BRIDGE_VARIABLES = 6
MAX_GRAPH_RECORDS = 64
TYPES = {XOR: "finite-parity-entailment", RUP: "boolean-cnf-decision",
         HALL: "hall-guard-unsatisfiability", LEAN: "registered-lean-proposition",
         WIDE_XOR: "wide-parity-entailment"}


@dataclass(frozen=True)
class MathematicalObject:
    """Immutable typed view of an existing canonical statement."""
    statement: str
    checker: str
    object_type: str
    object_id: str

    @classmethod
    def parse(cls, registry, statement):
        kind = registry.kind(statement)
        claim = json.loads(statement)["claim"]
        if kind == XOR:
            if encode(XOR, xor_problem(claim)) != statement:
                raise ValueError("noncanonical XOR object")
        elif kind == WIDE_XOR:
            if encode(WIDE_XOR, wide_normalize(claim)) != statement:
                raise ValueError("noncanonical wide XOR object")
        elif kind == RUP:
            if (set(claim) != {"cnf", "decision"} or claim["decision"] not in ("sat", "unsat")
                    or type(claim["cnf"]) is not list
                    or any(type(c) is not list or any(type(x) is not int or not 0 < abs(x) <= 100000
                                                     for x in c) for c in claim["cnf"])):
                raise ValueError("invalid CNF object")
        elif kind == HALL:
            if (set(claim) != {"n", "guards"} or type(claim["n"]) is not int
                    or not 1 <= claim["n"] <= 512 or type(claim["guards"]) is not list
                    or any(type(c) is not list or any(type(x) is not int or not 0 < abs(x) <= claim["n"]
                                                     for x in c) for c in claim["guards"])):
                raise ValueError("invalid Hall object")
        elif kind == LEAN:
            expected = {"claim_id", "theorem", "expected_type", "source", "source_sha256",
                        "registry_sha256", "lean_version"}
            if set(claim) != expected or any(type(v) is not str or not v for v in claim.values()):
                raise ValueError("invalid registered Lean object")
        else:
            raise ValueError("unsupported object type")
        return cls(statement, kind, TYPES[kind], _h(statement))

    def replay(self, registry, certificate):
        try:
            return (self == self.parse(registry, self.statement)
                    and registry.verify(self.statement, certificate))
        except (ValueError, TypeError, KeyError, OverflowError):
            return False


def _translate(raw):
    """Exact truth-table CNF of axioms AND negated goal, with fixed DIMACS map."""
    p = xor_problem(raw)
    names = sorted({v for e in p["axioms"] + [p["conclusion"]] for v in e["variables"]})
    if len(names) > MAX_BRIDGE_VARIABLES:
        raise ValueError("bridge supports at most six variables")
    mapping = {v: i + 1 for i, v in enumerate(names)}
    equations = p["axioms"] + [{"variables": p["conclusion"]["variables"],
                               "rhs": p["conclusion"]["rhs"] ^ 1}]
    cnf = []
    for equation in equations:
        variables = equation["variables"]
        for bits in product((0, 1), repeat=len(variables)):
            if sum(bits) % 2 != equation["rhs"]:
                cnf.append([mapping[v] if b == 0 else -mapping[v]
                            for v, b in zip(variables, bits)])
    return p, names, cnf


def _rup_tree(n):
    """Postorder full assignment blocking clauses, ending with the empty clause.

    Leaves are RUP if the input CNF is unsatisfiable; internal prefixes
    follow from their two child clauses. The registry checks every addition.
    """
    proof = []
    def visit(prefix):
        if len(prefix) < n:
            v = len(prefix) + 1
            visit(prefix + [v])
            visit(prefix + [-v])
        proof.append(prefix)
    visit([])
    return proof


def _model_int(names, model):
    return sum(model[v] << i for i, v in enumerate(names))


def verify_translation(registry, bridge):
    """Replay both sides and the deterministic translation; fail closed.

    A checked UNSAT encoding alone does not distinguish a theorem from
    inconsistent axioms. The source status and its evidence do.
    """
    try:
        if type(bridge) is not dict or bridge.get("version") != "xor-cnf/v1":
            return False
        source = MathematicalObject.parse(registry, bridge["source_statement"])
        target = MathematicalObject.parse(registry, bridge["target_statement"])
        if source.checker != XOR or target.checker != RUP:
            return False
        p, names, cnf = _translate(json.loads(source.statement)["claim"])
        mapping = bridge["variable_map"]
        if (type(mapping) is not dict or any(type(v) is not int for v in mapping.values())
                or mapping != {v: i + 1 for i, v in enumerate(names)}):
            return False
        if bridge.get("source_id") is not None and (bridge["source_id"] != source.object_id
                or bridge["source_status"] != PROVED):
            return False
        if bridge.get("target_id") is not None and bridge["target_id"] != target.object_id:
            return False
        rows, _ = autonomy._rows(p)
        status = bridge["source_status"]
        evidence = bridge["source_evidence"]
        target_cert = bridge["target_certificate"]
        if status == PROVED:
            if not source.replay(registry, evidence):
                return False
            decision = "unsat"
        elif status == "INCONSISTENT_AXIOMS":
            if (type(evidence) is not dict or set(evidence) != {"indices"}
                    or not autonomy.check_certificate(rows, evidence["indices"])):
                return False
            decision = "unsat"
        elif status == "COUNTERMODEL_FOUND":
            if type(evidence) is not dict or set(evidence) != {"model"}:
                return False
            model = evidence["model"]
            if (type(model) is not dict or set(model) != set(names)
                    or any(type(v) is not int or v not in (0, 1) for v in model.values())):
                return False
            expanded, _ = autonomy._rows(p, negate=True)
            if not all(autonomy._holds(row, _model_int(names, model)) for row in expanded):
                return False
            decision = "sat"
            if target_cert != {"model": [i + 1 if model[v] else -(i + 1)
                                         for i, v in enumerate(names)]}:
                return False
        else:
            return False
        return (target.statement == encode(RUP, {"cnf": cnf, "decision": decision})
                and target.replay(registry, target_cert))
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError, AttributeError):
        return False


def bridge_xor_cnf(knowledge, raw, *, source_id=None, persist=False):
    """Translate and replay a bounded XOR result as a SAT or RUP certificate.

    Optional admission records the RUP result and, for proved entailments,
    the exact available XOR record as provenance. Other statuses have no
    XOR lemma ID. A quarantined or mismatched explicit source is rejected.
    """
    if type(persist) is not bool:
        raise ValueError("persistence flag")
    p, names, cnf = _translate(raw)
    statement = encode(XOR, p)
    if source_id is not None:
        source = knowledge.lookup(source_id)
        if source is None or source["checker"] != XOR or source["statement"] != statement:
            raise ValueError("source does not replay or match the target")
    else:
        source = knowledge.lookup(_h(statement))
    if source is not None:
        status, evidence = PROVED, source["certificate"]
    else:
        result = knowledge.prove_xor(raw, reuse=False)
        status = result["status"]
        if status == PROVED:
            rows, _ = autonomy._rows(p)
            model = next(a for a in range(1 << len(names))
                         if all(autonomy._holds(row, a) for row in rows))
            evidence = {"indices": result["certificate_indices"], "axiom_model": model}
        elif status == "INCONSISTENT_AXIOMS":
            evidence = {"indices": result["certificate_indices"]}
        elif status == "COUNTERMODEL_FOUND":
            evidence = {"model": result["countermodel"]}
        else:
            raise RuntimeError("unsupported XOR result")
    if status == "COUNTERMODEL_FOUND":
        decision = "sat"
        cert = {"model": [i + 1 if evidence["model"][v] else -(i + 1)
                          for i, v in enumerate(names)]}
    else:
        decision, cert = "unsat", {"proof": _rup_tree(len(names))}
    bridge = {"version": "xor-cnf/v1", "source_statement": statement,
              "source_status": status, "source_evidence": evidence,
              "source_id": source["id"] if source is not None else None,
              "variable_map": {v: i + 1 for i, v in enumerate(names)},
              "target_statement": encode(RUP, {"cnf": cnf, "decision": decision}),
              "target_certificate": cert}
    if not verify_translation(knowledge.registry, bridge):
        raise RuntimeError("cross-domain translation replay failed")
    bridge["target_id"] = None
    if persist:
        deps = (source["id"],) if source is not None else ()
        try:
            bridge["target_id"] = knowledge.admit(bridge["target_statement"], cert, dependencies=deps)
            # Immutable pre-existing records can have different provenance.
            bridge["dependency_recorded"] = bool(deps and source["id"] in
                                                  knowledge.lookup(bridge["target_id"])["dependencies"])
        except ValueError:
            bridge["storage_unavailable"] = True
    return bridge


def knowledge_graph(knowledge, *, limit=MAX_GRAPH_RECORDS):
    """Read-only typed provenance projection; cross-type edges are not equivalences."""
    if type(limit) is not int or not 1 <= limit <= MAX_GRAPH_RECORDS:
        raise ValueError("graph record limit")
    rows = knowledge.memory.db.execute(
        "SELECT id FROM lemma WHERE status='verified' ORDER BY id LIMIT ?", (limit + 1,)).fetchall()
    nodes, unavailable = {}, []
    for (lid,) in rows[:limit]:
        item = knowledge.lookup(lid)
        if item is None:
            unavailable.append(lid)
            continue
        obj = MathematicalObject.parse(knowledge.registry, item["statement"])
        nodes[lid] = {"id": lid, "checker": obj.checker, "type": obj.object_type,
                      "dependencies": item["dependencies"]}
    edges = []
    for lid, node in nodes.items():
        for dep in node["dependencies"]:
            other = nodes.get(dep)
            edges.append({"from": lid, "to": dep, "kind": "provenance",
                          "within_projection": other is not None,
                          "cross_type": None if other is None else node["type"] != other["type"]})
    return {"nodes": list(nodes.values()), "edges": edges, "unavailable_ids": unavailable,
            "truncated": len(rows) > limit,
            "scope": "replayed typed provenance projection, not semantic equivalence"}
