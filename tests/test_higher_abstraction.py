import unittest

from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.registry import XOR, encode, xor_problem
from remetheon.memory.abstraction_benchmark import eq, problem
from remetheon.memory.discovery_benchmark import oracle, _check_result
from remetheon.memory.xor_abstraction import prove_renamed
from remetheon.memory.higher_abstraction import (
    linear_signature, discover_schemas, prove_schema, SchemaOptimizer,
)
from remetheon.memory.research_frontier import explore_frontier
from remetheon.memory.xor_transfer import PROVED


class HigherAbstraction(unittest.TestCase):
    def setUp(self):
        self.k = Knowledge(":memory:")
        self.addCleanup(self.k.close)
        self.source = problem("source", [eq("a", 0), eq("b", 0)], eq("ab", 0))
        self.lid = self.k.prove_xor(self.source)["lemma_id"]
        self.assertIsNotNone(self.lid)

    def test_linear_classes_beyond_variable_renaming(self):
        a = [eq("a", 0), eq("b", 0)]
        b = [eq("xy", 1), eq("yz", 0)]
        self.assertEqual(linear_signature(a), linear_signature(b))
        self.assertNotEqual(linear_signature(a), linear_signature([eq("x", 0), eq("x", 1)]))
        dependent = [eq("x", 0), eq("y", 0), eq("xy", 0)]
        self.assertEqual(linear_signature(dependent), linear_signature(list(reversed(dependent))))
        with self.assertRaises(ValueError):
            linear_signature([eq("x", 0)])

    def test_hierarchy_and_compression(self):
        other = problem("other", [eq("xy", 1), eq("yz", 0)], eq("xz", 1))
        oid = self.k.prove_xor(other)["lemma_id"]
        dep = problem("dependent", [eq("a", 0), eq("a", 0)], eq("", 0))
        did = self.k.admit(encode(XOR, xor_problem(dep)),
                           {"indices": [0, 1, 2], "axiom_model": 0})
        before = self.k.memory.export()
        report = discover_schemas(self.k)
        self.assertEqual(report["source_count"], 3)
        self.assertEqual(report["class_count"], 2)
        self.assertEqual(report["representative_reduction"], 1)
        groups = {g["rank"]: g for g in report["hierarchy"]}
        self.assertEqual(set(groups[2]["classes"][0]["source_ids"]), {self.lid, oid})
        self.assertEqual(groups[1]["classes"][0]["source_ids"], [did])
        self.assertEqual(before, self.k.memory.export())

    def test_transfer_beyond_renaming_and_rhs(self):
        p = problem("target", [eq("xy", 1), eq("yz", 0)], eq("xz", 1))
        old = prove_renamed(self.k, p, [self.lid])
        self.assertEqual(old["mode"], "cold")
        r = prove_schema(self.k, p)
        self.assertEqual(r["mode"], "schema-plan")
        self.assertEqual(r["status"], oracle(p))
        self.assertEqual(r["plan_depth"], 1)
        self.assertEqual(r["source_ids"], [self.lid])
        self.assertTrue(_check_result(p, r))

    def test_composition_and_intermediate_replay(self):
        p = problem("compose", [eq("x", 1), eq("y", 0), eq("z", 1)], eq("xyz", 0))
        before = self.k.memory.export()
        r = prove_schema(self.k, p)
        self.assertEqual(r["mode"], "schema-plan")
        self.assertEqual(r["plan_depth"], 2)
        self.assertEqual(len(r["plan"]), 2)
        self.assertEqual(r["certificate_indices"], [0, 1, 2, 3])
        for step in r["plan"]:
            q = problem("step", p["axioms"], step["conclusion"])
            self.assertTrue(self.k.registry.verify(encode(XOR, xor_problem(q)), step["certificate"]))
        self.assertTrue(_check_result(p, r))
        self.assertEqual(before, self.k.memory.export())
        self.assertEqual(r, prove_schema(self.k, p))

    def test_quarantine_and_persistence(self):
        p = problem("target", [eq("xy", 1), eq("yz", 0)], eq("xz", 1))
        r = prove_schema(self.k, p, persist=True)
        saved = r["lemma_id"]
        self.assertEqual(self.k.lookup(saved)["dependencies"], [self.lid])
        quarantine(self.k, self.lid)
        self.assertIsNone(self.k.lookup(saved))
        report = discover_schemas(self.k)
        self.assertEqual(set(report["unavailable_ids"]), {saved, self.lid})
        self.assertEqual(prove_schema(self.k, p)["reason"], "no_schemas")

    def test_negative_and_budget_controls(self):
        p = problem("compose", [eq("x", 1), eq("y", 0), eq("z", 1)], eq("xyz", 0))
        self.assertEqual(prove_schema(self.k, p, max_rounds=1)["reason"], "round_budget")
        self.assertEqual(prove_schema(self.k, p, max_subset_checks=1)["reason"], "subset_budget")
        self.assertEqual(prove_schema(self.k, p, max_facts=3)["reason"], "fact_budget")
        for q in (problem("opposite", p["axioms"], eq("xyz", 1)),
                  problem("conflict", p["axioms"] + [eq("x", 0)], eq("xyz", 0))):
            self.assertEqual(prove_schema(self.k, q)["mode"], "unavailable")
            r = SchemaOptimizer(self.k).prove(q)
            self.assertEqual(r["status"], oracle(q))
            self.assertNotEqual(r["status"], PROVED)
            self.assertTrue(_check_result(q, r))
        with self.assertRaises(ValueError):
            prove_schema(self.k, p, max_rounds=5)

    def test_frontier_integration(self):
        p = problem("frontier", [eq("x", 1), eq("y", 0), eq("z", 1)], eq("xyz", 0))
        report = explore_frontier(self.k, [p], max_evaluations=2,
                                  schema_abstraction=True, metacognition=True)
        self.assertEqual(report["summary"]["verified"], 2)
        for row in report["records"]:
            self.assertEqual(row["result"]["mode"], "schema-plan")
            self.assertTrue(_check_result(row["problem"], row["result"]))


if __name__ == "__main__":
    unittest.main()
