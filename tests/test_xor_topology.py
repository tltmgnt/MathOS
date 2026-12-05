import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.adaptive_discovery import AdaptiveDiscovery
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.xor_topology import analyze_topology, prove_gap
from remetheon.memory.xor_transfer import PROVED


class Topology(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        self.source = problem("rule", [eq("abc", 1), eq("c", 0)], eq("ab", 1))
        self.lid = self.k.prove_xor(self.source)["lemma_id"]
        self.assertIsNotNone(self.lid)
        self.target = problem("target", [eq("a", 1), eq("bc", 0), eq("c", 0)], eq("ab", 1))

    def test_topology_frontier_and_invariants(self):
        before = self.k.memory.export()
        report = analyze_topology(self.k, self.target)
        self.assertFalse(report["goal_grounded"])
        self.assertEqual(report["unprovided_frontier"], [eq("abc", 1)])
        self.assertEqual(report["graph"]["vertices"], 6)
        self.assertEqual(report["graph"]["edges"], 3)
        self.assertEqual(report["graph"]["beta0"], 3)
        self.assertEqual(report["graph"]["beta1"], 0)
        self.assertEqual(before, self.k.memory.export())

    def test_gap_replay_and_provenance(self):
        before = self.k.memory.export()
        r = prove_gap(self.k, self.target)
        self.assertEqual(r["mode"], "gap-plan")
        self.assertEqual(r["status"], PROVED)
        self.assertEqual(r["synthesized_bridges"], 1)
        self.assertEqual(r["source_ids"], [self.lid])
        self.assertEqual(r["certificate_indices"], [0, 1, 2, 3])
        self.assertTrue(_check_result(self.target, r))
        self.assertEqual(oracle(self.target), PROVED)
        self.assertEqual(before, self.k.memory.export())
        self.assertEqual(r, prove_gap(self.k, self.target))
        saved = prove_gap(self.k, self.target, persist=True)
        self.assertEqual(self.k.lookup(saved["lemma_id"])["dependencies"], [self.lid])
        quarantine(self.k, self.lid)
        self.assertIsNone(self.k.lookup(saved["lemma_id"]))
        self.assertEqual(analyze_topology(self.k, self.target)["unavailable_source_ids"],
                         [self.lid])
        self.assertEqual(prove_gap(self.k, self.target)["mode"], "unavailable")

    def test_cycles_do_not_create_facts(self):
        a, b, ab = eq("a", 0), eq("b", 0), eq("ab", 0)
        ids = [self.k.prove_xor(problem("left", [b, ab], a))["lemma_id"],
               self.k.prove_xor(problem("right", [a, ab], b))["lemma_id"]]
        target = problem("cycle", [ab], a)
        report = analyze_topology(self.k, target, template_ids=ids)
        self.assertFalse(report["goal_grounded"])
        self.assertEqual(report["graph"]["beta1"], 2)
        self.assertEqual(prove_gap(self.k, target, template_ids=ids)["mode"], "unavailable")
        self.assertEqual(oracle(target), "COUNTERMODEL_FOUND")

    def test_negative_and_budget_controls(self):
        missing = problem("missing", [eq("a", 1), eq("c", 0)], eq("ab", 1))
        opposite = problem("opposite", self.target["axioms"], eq("ab", 0))
        conflict = problem("conflict", self.target["axioms"] + [eq("a", 0)], eq("ab", 1))
        for p in (missing, opposite, conflict):
            with self.subTest(p=p["id"]):
                self.assertEqual(prove_gap(self.k, p)["mode"], "unavailable")
                r = AdaptiveDiscovery(self.k).prove(p, topology=True)
                self.assertEqual(r["status"], oracle(p))
                self.assertTrue(_check_result(p, r))
        self.assertEqual(prove_gap(self.k, self.target, max_steps=1)["reason"], "step_budget")
        self.assertEqual(prove_gap(self.k, self.target, max_rule_checks=1)["reason"], "rule_budget")
        with self.assertRaises(ValueError):
            prove_gap(self.k, self.target, max_pair_checks=0)

    def test_adaptive_integration(self):
        r = AdaptiveDiscovery(self.k).prove(self.target, topology=True)
        self.assertEqual(r["mode"], "gap-plan")
        self.assertEqual(r["search_calls"], 0)
        self.assertEqual(r["route_attempts"][-1]["route"], "gap-plan")
        self.assertTrue(_check_result(self.target, r))


if __name__ == "__main__":
    unittest.main()
