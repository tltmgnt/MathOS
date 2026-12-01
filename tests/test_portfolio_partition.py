import itertools
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.portfolio_partition import (
    partition_report, kernel_check_partition, PartitionCheckpoint)
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory
from mathos.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import eq, rule, TRUE


class PartitionTests(unittest.TestCase):
    def test_complete_partition_and_missing_split_rejection(self):
        model = {"routes": [0, 1, 2], "scenarios": [
            {"weight": 3, "live": [0]}, {"weight": 4, "live": [1]},
            {"weight": 2, "live": [2]}]}
        for k in range(4):
            splits, selected = [], []
            scores = [sum(row["weight"] for row in model["scenarios"]
                          if set(row["live"]).intersection(c))
                      for size in range(k + 1)
                      for c in itertools.combinations(model["routes"], size)]
            optimum = max(scores)
            last = None
            while True:
                r = partition_report(model, k, splits, selected)
                self.assertLessEqual(r["lower"], optimum)
                self.assertGreaterEqual(r["upper"], optimum)
                if last:
                    self.assertGreaterEqual(r["lower"], last["lower"])
                    self.assertLessEqual(r["upper"], last["upper"])
                if r["lower"] == r["upper"]:
                    break
                eligible = [p for p, c in r["leaves"].items()
                            if c["upper"] > r["lower"] and c["remaining"]
                            and len(c["fixed"]) < k]
                self.assertTrue(eligible)
                splits.append(eligible[0])
                selected, last = r["selected"], r
            self.assertEqual(r["lower"], optimum)
        for bad in (["1"], ["", ""], ["", "1", "11", "111"]):
            with self.assertRaises(ValueError):
                partition_report(model, 1, bad, [])

    def _lifecycle(self, lean, imports, inject_failure=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "partition.sqlite"
            mem = TheoremMemory(Path(directory) / "theorems.sqlite")
            cp = PartitionCheckpoint(path)
            try:
                goal = eq(57)
                ctx = ContextualDiscovery(mem, [], goal)
                direct = mem.admit(goal, {"kind": "term",
                                        "term": primitive(goal, ctx.profile)})
                truth = mem.admit(TRUE, {"kind": "term",
                                        "term": primitive(TRUE, ctx.profile)})
                bridge = rule(mem, TRUE, 57)
                other = mem.compose(goal, bridge, [truth])
                scenarios = {"base": ([], 1), "direct": ([direct], 3),
                             "bridge": ([bridge], 2)}
                opts = dict(lean_executable=lean, lean_path=imports)
                first = cp.step(ctx, scenarios, 2, max_splits=0, **opts)
                self.assertEqual((first["lower"], first["upper"]), (0, 6))
                opts["expected_model_id"] = first["model_id"]
                if inject_failure:
                    dump = list(cp.db.iterdump())
                    with patch("mathos.memory.portfolio_partition.kernel_check_partition",
                               side_effect=TimeoutError("verification unavailable")):
                        with self.assertRaises(TimeoutError):
                            cp.step(ctx, scenarios, 2, **opts)
                    self.assertEqual(list(cp.db.iterdump()), dump)
                cp.close()
                cp = PartitionCheckpoint(path)
                for _ in range(4):
                    final = cp.step(ctx, scenarios, 2, max_splits=1, **opts)
                    if final["lower"] == final["upper"]:
                        break
                self.assertEqual((final["lower"], final["upper"]), (6, 6))
                self.assertEqual(set(final["selected_records"]), {direct, other})
                mem.quarantine(bridge, "withdraw support")
                with self.assertRaises(ValueError):
                    cp.step(ctx, scenarios, 2, **opts)
            finally:
                cp.close()
                mem.close()

    def test_simulated_restart_rollback_and_staleness(self):
        with patch("mathos.memory.general_theorem.check",
                   side_effect=lambda goal, **kw: {**obligation(goal), "status": "kernel_checked"}):
            with patch("mathos.memory.portfolio_partition.kernel_check_partition",
                       side_effect=lambda m,k,s,w,**kw: partition_report(m,k,s,w)):
                self._lifecycle("unused", "unused", True)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_partition_kernel_restart(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        self._lifecycle(lean, os.environ["LEAN_PATH"])
