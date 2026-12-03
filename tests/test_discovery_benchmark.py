import tempfile
import unittest
from pathlib import Path

from remetheon.memory.discovery_benchmark import corpus, run, oracle
from remetheon.memory.knowledge import Knowledge
from remetheon.memory.lifecycle import quarantine
from remetheon.memory.xor_transfer import prove_with_transfer


class Benchmark(unittest.TestCase):
    def test_frozen_split_and_control_families(self):
        report = run()
        self.assertTrue(report["all_results_oracle_checked"])
        self.assertEqual(report["training_cases"], 6)
        self.assertEqual(report["summary"]["cases"], 30)
        self.assertEqual(report["summary"]["baseline_search_calls"], 30)
        self.assertEqual(report["summary"]["transfer_search_calls"], 24)
        self.assertEqual(report["families"]["augmented-tree"]["transfer_hits"], 6)
        for family in ("opposite-conclusion", "missing-premise", "inconsistent", "unseen-disjoint"):
            self.assertEqual(report["families"][family]["transfer_hits"], 0)
        self.assertEqual(report["families"]["unseen-disjoint"]["proved"], 6)

    def test_reproducible_and_seeded(self):
        self.assertEqual(run(42), run(42))
        self.assertNotEqual(run(42)["corpus_sha256"], run(43)["corpus_sha256"])
        with self.assertRaises(ValueError):
            corpus(-1)

    def test_transfer_persistence_and_quarantine(self):
        train, test = corpus()
        target = test[0][1]
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "memory.db")
            k = Knowledge(path)
            try:
                source = k.prove_xor(train[0])["lemma_id"]
                result = prove_with_transfer(k, target, [source], persist=True)
                self.assertTrue(result["transfer_hit"])
                lid = result["lemma_id"]
                self.assertNotEqual(lid, source)
                self.assertEqual(k.lookup(lid)["dependencies"], [source])
            finally:
                k.close()
            k = Knowledge(path)
            try:
                self.assertTrue(k.prove_xor(target)["memory_hit"])
                quarantine(k, source)
                self.assertIsNone(k.lookup(lid))
                cold = prove_with_transfer(k, target, [source])
                self.assertFalse(cold["transfer_hit"])
                self.assertEqual(cold["status"], oracle(target))
            finally:
                k.close()

    def test_no_exact_hit_and_bound(self):
        train, _ = corpus()
        k = Knowledge(":memory:")
        try:
            lid = k.prove_xor(train[0])["lemma_id"]
            self.assertFalse(prove_with_transfer(k, train[0], [lid])["transfer_hit"])
            with self.assertRaises(ValueError):
                prove_with_transfer(k, train[0], [lid] * 33)
        finally:
            k.close()


if __name__ == "__main__":
    unittest.main()
