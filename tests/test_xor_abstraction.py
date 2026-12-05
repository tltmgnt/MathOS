import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.xor_abstraction import abstract_support, prove_renamed, prove_composed
from remetheon.memory.abstraction_benchmark import run, eq, problem


class Abstraction(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        self.a = eq("ab", 0)
        self.b = eq("bc", 1)
        self.c = eq("ac", 1)
        self.d = eq("cd", 0)
        self.goal = eq("ad", 1)
        self.first = self.k.prove_xor(problem("first", [self.a, self.b], self.c))["lemma_id"]
        self.second = self.k.prove_xor(problem("second", [self.c, self.d], self.goal))["lemma_id"]

    def test_canonical_pattern_and_budget(self):
        p = problem("rename", [eq("xy", 0), eq("yz", 1)], eq("xz", 1))
        other = self.k.prove_xor(p)["lemma_id"]
        self.assertEqual(abstract_support(self.k, self.first), abstract_support(self.k, other))
        self.assertIsNone(abstract_support(self.k, self.first, max_mappings=1))

    def test_rename_persistence_and_quarantine(self):
        p = problem("rename", [eq("xy", 0), eq("yz", 1)], eq("xz", 1))
        r = prove_renamed(self.k, p, [self.first], persist=True)
        self.assertEqual(r["mode"], "renamed")
        self.assertEqual(self.k.lookup(r["lemma_id"])["dependencies"], [self.first])
        quarantine(self.k, self.first)
        self.assertIsNone(self.k.lookup(r["lemma_id"]))
        self.assertEqual(prove_renamed(self.k, p, [self.first])["mode"], "cold")

    def test_budget_exhaustion_falls_back(self):
        p = problem("rename", [eq("xz", 0), eq("yz", 1), eq("xw", 0)], eq("xy", 1))
        r = prove_renamed(self.k, p, [self.first], max_mappings=1)
        self.assertEqual(r["mode"], "cold")
        self.assertTrue(r["mapping_budget_exhausted"])
        self.assertTrue(r["proof_checked"])

    def test_composition_and_missing_premises(self):
        p = problem("compose", [self.a, self.b, self.d], self.goal)
        r = prove_composed(self.k, p, self.first, self.second, persist=True)
        self.assertEqual(r["mode"], "composed")
        self.assertEqual(set(self.k.lookup(r["lemma_id"])["dependencies"]), {self.first, self.second})
        missing = problem("missing", [self.a, self.d], self.goal)
        r = prove_composed(self.k, missing, self.first, self.second)
        self.assertEqual(r["mode"], "cold")
        self.assertEqual(r["status"], "COUNTERMODEL_FOUND")

    def test_composition_cancels_shared_rows(self):
        # a+b=0 and b+c=1 imply a+c=1. Together with a+b=0,
        # the intermediate implies b+c=1. Target includes both actual rows.
        second = self.k.prove_xor(problem("cancel", [self.c, self.a], self.b))["lemma_id"]
        # Add an irrelevant row to avoid an exact target identity.
        p = problem("cancel-target", [self.a, self.b, self.d], self.b)
        r = prove_composed(self.k, p, self.first, second)
        self.assertEqual(r["mode"], "composed")
        self.assertEqual(r["certificate_indices"], [1, 3])

    def test_synthetic_benchmark(self):
        report = run()
        self.assertEqual(report, run())
        self.assertTrue(report["all_results_oracle_checked"])
        self.assertEqual(report["summary"]["cases"], 26)
        self.assertEqual(report["summary"]["renamed_hits"], 6)
        self.assertEqual(report["summary"]["composition_hits"], 1)
        self.assertEqual(report["summary"]["reuse_search_calls"], 19)


if __name__ == "__main__":
    unittest.main()
