import unittest

from remetheon.proof_review_benchmark import evaluate


class FrozenBenchmarkTests(unittest.TestCase):
    def test_frozen_shared_obligations(self):
        result = evaluate()
        self.assertEqual(result["analyzer"]["missed"], 0)
        self.assertEqual(result["analyzer"]["spurious"], 0)
        baseline = result["comparator_direct_open_inputs"]
        self.assertGreater(baseline["missed"], 0)
        self.assertGreater(baseline["spurious"], 0)
