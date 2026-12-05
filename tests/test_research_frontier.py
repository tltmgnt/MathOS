import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.research_frontier import explore_frontier
from remetheon.memory.xor_transfer import PROVED


def positive():
    return problem("recursive", [eq("a", 1), eq("b", 0), eq("c", 1)], eq("abc", 0))


def negative(k):
    source = problem("source", [eq("ab", 0), eq("b", 0)], eq("a", 0))
    assert k.prove_xor(source)["lemma_id"]
    return problem("gap", [eq("ab", 0), eq("c", 0)], eq("a", 0))


class ResearchFrontier(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)

    def check_records(self, report):
        for row in report["records"]:
            p, r = row["problem"], row["result"]
            self.assertEqual(r["status"], oracle(p))
            self.assertTrue(_check_result(p, r))
            self.assertFalse(row["novelty_established"])
            if r["status"] == PROVED:
                from remetheon.memory.registry import XOR, encode, xor_problem
                self.assertTrue(self.k.registry.verify(encode(XOR, xor_problem(p)), row["certificate"]))
            else:
                self.assertIsNone(row["certificate"])

    def test_recursive_expansion(self):
        before = self.k.memory.export()
        report = explore_frontier(self.k, [positive()], max_evaluations=2)
        self.assertEqual(report["summary"]["verified"], 2)
        self.assertEqual(report["summary"]["recursive_pairwise"], 1)
        goal = report["records"][1]
        self.assertEqual(goal["problem"]["conclusion"], eq("abc", 0))
        self.assertEqual(goal["depth"], 2)
        self.assertEqual(len(goal["parents"]), 2)
        self.assertEqual(before, self.k.memory.export())
        self.assertEqual(report, explore_frontier(self.k, [positive()], max_evaluations=2))
        self.check_records(report)

    def test_countermodel_refinement_not_assumption(self):
        seed = negative(self.k)
        before = self.k.memory.export()
        report = explore_frontier(self.k, [seed], max_evaluations=2)
        first, second = report["records"]
        self.assertEqual(first["origin"], "topological-gap")
        self.assertEqual(first["problem"]["conclusion"], eq("b", 0))
        self.assertEqual(second["origin"], "countermodel-refinement")
        self.assertEqual(second["problem"]["conclusion"], eq("b", 1))
        self.assertEqual(report["summary"]["countermodels"], 2)
        self.assertEqual(report["summary"]["verified"], 0)
        self.assertEqual(before, self.k.memory.export())
        self.check_records(report)

    def test_consistency_and_seed_deduplication(self):
        p = positive()
        duplicate = problem("duplicate", list(reversed(p["axioms"])), p["conclusion"])
        conflict = problem("conflict", [eq("a", 0), eq("a", 1)], eq("a", 0))
        report = explore_frontier(self.k, [p, duplicate, conflict], max_evaluations=1)
        self.assertEqual(len(report["seeds"]), 2)
        self.assertEqual(report["seeds"][1]["status"], "inconsistent")
        self.assertEqual(report["seeds"][1]["evidence"]["status"], "INCONSISTENT_AXIOMS")
        self.assertEqual(report["summary"]["evaluations"], 1)
        self.check_records(report)

    def test_persistence_is_verified(self):
        report = explore_frontier(self.k, [positive()], max_evaluations=2, persist=True)
        self.assertEqual(report["summary"]["admitted"], 2)
        for row in report["records"]:
            self.assertIsNotNone(self.k.lookup(row["admitted_id"]))
        self.check_records(report)

    def test_pair_budget_and_depth(self):
        report = explore_frontier(self.k, [positive()], max_pair_checks=1)
        self.assertEqual(report["summary"]["pair_checks"], 1)
        self.assertTrue(report["pair_truncated"])
        self.assertEqual(report["summary"]["evaluations"], 1)
        report = explore_frontier(self.k, [positive()], max_depth=1)
        self.assertEqual(report["summary"]["recursive_pairwise"], 0)
        self.assertTrue(all(r["depth"] == 1 for r in report["records"]))
        self.check_records(report)
        with self.assertRaises(ValueError):
            explore_frontier(self.k, [positive()], max_evaluations=49)
        with self.assertRaises(ValueError):
            explore_frontier(self.k, [])

    def test_fair_seed_scheduling(self):
        p = positive()
        other = problem("other", [eq("x", 1), eq("y", 1), eq("z", 0)], eq("xyz", 0))
        report = explore_frontier(self.k, [p, other], max_evaluations=2)
        self.assertEqual({r["seed_id"] for r in report["records"]}, {"recursive", "other"})
        self.check_records(report)


if __name__ == "__main__":
    unittest.main()
