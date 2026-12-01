import itertools
import os
import shutil
import unittest

from mathos.memory.portfolio_compaction import compact_partition, kernel_compact_partition
from mathos.memory.portfolio_partition import partition_report
from scripts.source_portfolio_optimization_benchmark import compare


class CompactPartitionTests(unittest.TestCase):
    def test_redundant_tree_collapses_and_witness_survives(self):
        model = {"routes": [0, 1, 2], "scenarios": [{"weight": 8, "live": [0, 1, 2]}]}
        r = compact_partition(model, 1, ["", "0", "00"], [0])
        self.assertEqual((r["nodes_before"], r["nodes_after"]), (7, 1))
        self.assertEqual(r["selected"], [0])
        self.assertEqual((r["after"]["lower"], r["after"]["upper"]), (8, 8))

    def test_compaction_does_not_weaken_finite_intervals(self):
        for weights in itertools.product((0, 1, 3), repeat=3):
            model = {"routes": [0, 1, 2], "scenarios": [
                {"weight": w, "live": [i]} for i, w in enumerate(weights)]}
            for k in (1, 2, 3):
                splits = ["", "0", "00"] + (["1", "10", "01"] if k >= 2 else [])
                if k == 3:
                    splits += ["11"]
                before = partition_report(model, k, splits, [])
                report = compact_partition(model, k, splits, [])
                self.assertEqual(report["after"]["lower"], before["lower"])
                self.assertLessEqual(report["after"]["upper"], before["upper"])
                self.assertLessEqual(report["nodes_after"], report["nodes_before"])
        with self.assertRaises(ValueError):
            compact_partition(model, 1, ["1"], [])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_compression_and_matched_arms(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        opts = dict(lean_executable=lean, lean_path=os.environ["LEAN_PATH"])
        model = {"routes": [0, 1, 2], "scenarios": [{"weight": 8, "live": [0, 1, 2]}]}
        r = kernel_compact_partition(model, 1, ["", "0", "00"], [0], **opts)
        self.assertEqual(r["nodes_after"], 1)
        runs = compare(model, 1, **opts)
        for run in runs:
            self.assertEqual(run["status"], "complete")
            self.assertEqual((run["report"]["lower"], run["report"]["upper"]), (8, 8))
            self.assertGreater(run["kernel_calls"], 0)
        deferred = compare(model, 1, work_cap=1, **opts)
        self.assertTrue(all(r["status"] == "deferred" for r in deferred))
