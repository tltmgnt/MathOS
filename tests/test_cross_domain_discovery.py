import copy
import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.mathematical_ir import bridge_xor_cnf, knowledge_graph
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.cross_domain_discovery import (
    recognize_affine, verify_correspondence, hybrid_prove, verify_hybrid, discover_hybrid,
)
from remetheon.memory.xor_transfer import PROVED


def parity(*variables, rhs):
    return {"variables": list(variables), "rhs": rhs}


EQUAL = [[1, -2], [-1, 2]]
CHAIN = EQUAL + [[2, -3], [-2, 3]]


class CrossDomainDiscovery(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def test_affine_recognition_and_free_variables(self):
        for n, cnf, status, dimension in (
            (3, EQUAL, "affine", 2), (3, [[1], [-2]], "affine", 1),
            (3, [], "affine", 3), (0, [], "affine", 0),
            (0, [[]], "empty", None), (2, [[1], [-1]], "empty", None),
        ):
            r = recognize_affine(n, cnf)
            self.assertEqual((r["status"], r["dimension"]), (status, dimension))
            self.assertTrue(verify_correspondence(r))
            self.assertEqual(r, recognize_affine(n, cnf))

    def test_nonaffine_witness_and_sat_only(self):
        r = recognize_affine(2, [[1, 2]])
        self.assertEqual(r["status"], "nonaffine")
        self.assertTrue(verify_correspondence(r))
        bad = copy.deepcopy(r)
        bad["closure_witness"]["missing"] = bad["closure_witness"]["anchor"]
        self.assertFalse(verify_correspondence(bad))
        for goal, expected in ((parity(rhs=0), PROVED),
                               (parity("x1", rhs=1), "COUNTERMODEL_FOUND")):
            result = hybrid_prove(self.k, 2, [[1, 2]], goal)
            self.assertEqual(result["status"], expected)
            self.assertEqual(result["route"], "sat-only")
            self.assertIsNone(result["algebra"])
            self.assertTrue(verify_hybrid(self.k.registry, result))

    def test_hybrid_entailment_countermodel_and_inconsistency(self):
        before = self.k.memory.export()
        for cnf, goal, expected in (
            (CHAIN, parity("x1", "x3", rhs=0), PROVED),
            (CHAIN, parity("x1", "x3", rhs=1), "COUNTERMODEL_FOUND"),
            (EQUAL, parity("x3", rhs=1), "COUNTERMODEL_FOUND"),
            ([[1], [-1]], parity("x3", rhs=0), "INCONSISTENT_AXIOMS"),
            ([], parity(rhs=0), PROVED),
        ):
            result = hybrid_prove(self.k, 3, cnf, goal)
            self.assertEqual(result["status"], expected)
            self.assertIsNotNone(result["algebra"])
            self.assertTrue(verify_hybrid(self.k.registry, result))
        self.assertEqual(before, self.k.memory.export())

    def test_roundtrip_from_existing_bridge(self):
        import json
        p = problem("source", [eq("ab", 0), eq("bc", 1)], eq("ac", 0))
        bridge = bridge_xor_cnf(self.k, p)
        cnf = json.loads(bridge["target_statement"])["claim"]["cnf"]
        report = recognize_affine(3, cnf)
        self.assertEqual(report["status"], "affine")
        self.assertEqual(report["model_count"], 2)
        result = hybrid_prove(self.k, 3, cnf, parity("x1", "x3", rhs=1))
        self.assertEqual(result["status"], PROVED)
        self.assertTrue(verify_hybrid(self.k.registry, result))

    def test_persist_reverse_dependency_and_quarantine(self):
        result = hybrid_prove(self.k, 3, CHAIN, parity("x1", "x3", rhs=0), persist=True)
        self.assertIsNotNone(result["sat_id"])
        self.assertIsNotNone(result["xor_id"])
        self.assertIn(result["sat_id"], self.k.lookup(result["xor_id"])["dependencies"])
        self.assertTrue(any(e["cross_type"] for e in knowledge_graph(self.k)["edges"]))
        quarantine(self.k, result["sat_id"])
        self.assertIsNone(self.k.lookup(result["xor_id"]))
        self.assertTrue(verify_hybrid(self.k.registry, result))

    def test_tamper_rejection(self):
        result = hybrid_prove(self.k, 3, CHAIN, parity("x1", "x3", rhs=0))
        for path, value in (
            (("status",), "INCONSISTENT_AXIOMS"),
            (("goal", "rhs"), 1),
            (("correspondence", "dimension"), 2),
            (("correspondence", "axioms"), [parity(rhs=0)]),
            (("sat_certificate",), {"proof": [[1]]}),
            (("algebra", "certificate"), {"indices": [0], "axiom_model": 0}),
        ):
            bad = copy.deepcopy(result)
            node = bad
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            self.assertFalse(verify_hybrid(self.k.registry, bad), path)

    def test_discovery_budget_and_negative_controls(self):
        report = discover_hybrid(self.k, 3, CHAIN, limit=12)
        self.assertEqual(len(report["records"]), 12)
        self.assertTrue(report["truncated"])
        self.assertGreater(report["verified"], 0)
        self.assertTrue(all(verify_hybrid(self.k.registry, r) for r in report["records"]))
        self.assertEqual(discover_hybrid(self.k, 1, [[]])["stop_reason"], "inconsistent_seed")
        for n, cnf in ((7, []), (1, [[True]]), (1, [[2]]), (1, [[]] * 129)):
            with self.assertRaises(ValueError):
                recognize_affine(n, cnf)
        with self.assertRaises(ValueError):
            discover_hybrid(self.k, 3, CHAIN, limit=25)
        with self.assertRaises(ValueError):
            hybrid_prove(self.k, 3, CHAIN, parity("x4", rhs=0))


if __name__ == "__main__":
    unittest.main()
