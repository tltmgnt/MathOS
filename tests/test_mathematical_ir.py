import copy
import itertools
import json
import os
import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.registry import XOR, RUP, HALL, LEAN, encode
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.lean_bridge import remember_registered
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle
from remetheon.memory.xor_transfer import PROVED
from remetheon.memory.mathematical_ir import (
    MathematicalObject, bridge_xor_cnf, verify_translation, knowledge_graph,
)


def example(rhs=1):
    return problem("parity", [eq("ab", 0), eq("bc", 1)], eq("ac", rhs))


class MathematicalIR(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def assert_assignment_equivalence(self, bridge):
        p = json.loads(bridge["source_statement"])["claim"]
        cnf = json.loads(bridge["target_statement"])["claim"]["cnf"]
        names = sorted(bridge["variable_map"])
        for bits in itertools.product((0, 1), repeat=len(names)):
            model = dict(zip(names, bits))
            def holds(e):
                return sum(model[v] for v in e["variables"]) % 2 == e["rhs"]
            expected = all(holds(a) for a in p["axioms"]) and not holds(p["conclusion"])
            actual = all(any(bits[abs(lit) - 1] == int(lit > 0) for lit in c) for c in cnf)
            self.assertEqual(actual, expected)

    def test_three_statuses_and_constants(self):
        p = example()
        conflict = example()
        conflict["axioms"].append(eq("ab", 1))
        constant = problem("constant", [eq("", 0)], eq("", 0))
        before = self.k.memory.export()
        for q in (p, example(0), conflict, constant,
                  problem("false-constant", [eq("", 0)], eq("", 1))):
            b = bridge_xor_cnf(self.k, q)
            self.assertEqual(b["source_status"], oracle(q))
            self.assertTrue(verify_translation(self.k.registry, b))
            self.assert_assignment_equivalence(b)
            expected = "sat" if b["source_status"] == "COUNTERMODEL_FOUND" else "unsat"
            self.assertEqual(json.loads(b["target_statement"])["claim"]["decision"], expected)
        self.assertEqual(self.k.memory.export(), before)

    def test_tampered_bridges_fail(self):
        b = bridge_xor_cnf(self.k, example())
        changes = [
            {"source_evidence": {"indices": [0], "axiom_model": 0}},
            {"source_status": "INCONSISTENT_AXIOMS"},
            {"target_statement": encode(RUP, {"cnf": [[]], "decision": "unsat"})},
            {"target_certificate": {"proof": [[1]]}},
            {"variable_map": {"a": True, "b": 2, "c": 3}},
            {"source_id": "0" * 64},
            {"target_id": "0" * 64},
        ]
        for change in changes:
            with self.subTest(change=change):
                bad = copy.deepcopy(b)
                bad.update(change)
                self.assertFalse(verify_translation(self.k.registry, bad))
        sat = bridge_xor_cnf(self.k, example(0))
        sat["target_certificate"]["model"].reverse()
        self.assertFalse(verify_translation(self.k.registry, sat))

    def test_cross_type_provenance_and_quarantine(self):
        p = example()
        lid = self.k.prove_xor(p)["lemma_id"]
        b = bridge_xor_cnf(self.k, p, source_id=lid, persist=True)
        self.assertTrue(b["dependency_recorded"])
        self.assertEqual(self.k.lookup(b["target_id"])["dependencies"], [lid])
        graph = knowledge_graph(self.k)
        self.assertEqual({n["checker"] for n in graph["nodes"]}, {XOR, RUP})
        self.assertEqual(graph["edges"], [{"from": b["target_id"], "to": lid,
                                          "kind": "provenance", "within_projection": True,
                                          "cross_type": True}])
        quarantine(self.k, lid)
        self.assertIsNone(self.k.lookup(b["target_id"]))
        self.assertEqual(set(knowledge_graph(self.k)["unavailable_ids"]), {lid, b["target_id"]})
        # Historical evidence can replay independently of availability in memory.
        self.assertTrue(verify_translation(self.k.registry, b))
        with self.assertRaises(ValueError):
            bridge_xor_cnf(self.k, p, source_id=lid)

    def test_existing_record_provenance_not_rewritten(self):
        p = example()
        b = bridge_xor_cnf(self.k, p, persist=True)
        self.assertFalse(b["dependency_recorded"])
        lid = self.k.prove_xor(p)["lemma_id"]
        second = bridge_xor_cnf(self.k, p, source_id=lid, persist=True)
        self.assertEqual(second["target_id"], b["target_id"])
        self.assertFalse(second["dependency_recorded"])
        self.assertEqual(self.k.lookup(second["target_id"])["dependencies"], [])

    def test_types_and_hall_adapter(self):
        groups = [[1, 2], [3, 4], [5, 6]]
        buckets = [[1, 3, 5], [2, 4, 6]]
        clauses = groups + [[-x, -y] for b in buckets for x, y in itertools.combinations(b, 2)]
        lid = self.k.remember_hall(6, clauses, {"decision": "unsat", "groups": groups, "buckets": buckets})
        r = self.k.lookup(lid)
        obj = MathematicalObject.parse(self.k.registry, r["statement"])
        self.assertEqual(obj.checker, HALL)
        self.assertTrue(obj.replay(self.k.registry, r["certificate"]))
        self.assertFalse(obj.replay(self.k.registry, {"proof": [[]]}))
        with self.assertRaises(ValueError):
            MathematicalObject.parse(self.k.registry, encode("unknown/v1", {}))
        with self.assertRaises(ValueError):
            MathematicalObject.parse(self.k.registry, encode(RUP, {"cnf": [[True]], "decision": "sat"}))

    def test_bounds_and_source_binding(self):
        with self.assertRaises(ValueError):
            bridge_xor_cnf(self.k, problem("too-wide", [eq("abcdefg", 0)], eq("a", 0)))
        lid = self.k.prove_xor(example())["lemma_id"]
        with self.assertRaises(ValueError):
            bridge_xor_cnf(self.k, example(0), source_id=lid)
        bridge_xor_cnf(self.k, example(), source_id=lid, persist=True)
        self.assertTrue(knowledge_graph(self.k, limit=1)["truncated"])
        with self.assertRaises(ValueError):
            knowledge_graph(self.k, limit=65)

    @unittest.skipUnless(os.environ.get("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_registered_lean_adapter(self):
        lid = remember_registered(self.k, "SAT1_LENGTH")
        r = self.k.lookup(lid)
        obj = MathematicalObject.parse(self.k.registry, r["statement"])
        self.assertEqual(obj.checker, LEAN)
        self.assertTrue(obj.replay(self.k.registry, r["certificate"]))
        self.assertEqual(knowledge_graph(self.k)["nodes"][0]["type"], "registered-lean-proposition")


if __name__ == "__main__":
    unittest.main()
