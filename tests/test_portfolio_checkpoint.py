import itertools
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from mathos.memory.contextual_discovery import ContextualDiscovery
from mathos.memory.portfolio_checkpoint import PortfolioCheckpoint, _next_subset
from mathos.memory.portfolio_topk import check_topk_certificate
from mathos.memory.proof_discovery import primitive
from mathos.memory.theorem_memory import TheoremMemory
from mathos.memory.universal_ir import obligation
from scripts.contextual_strategy_benchmark import eq, rule, TRUE


def simulated_check(goal, **kwargs):
    return {**obligation(goal), "status": "kernel_checked"}


class PortfolioCheckpointTests(unittest.TestCase):
    def test_cursor_complete_without_repetition(self):
        for n in range(7):
            for k in range(8):
                current, actual = [], []
                while current is not None:
                    actual.append(tuple(current))
                    current = _next_subset(current, n, k)
                expected = [subset for size in range(min(n, k) + 1)
                            for subset in itertools.combinations(range(n), size)]
                self.assertEqual(actual, expected)

    def _lifecycle(self, lean, imports, inject_failure=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.sqlite"
            mem = TheoremMemory(Path(directory) / "theorems.sqlite")
            cp = PortfolioCheckpoint(path)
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
                opts = {"lean_executable": lean, "lean_path": imports}
                initial = cp.step(ctx, scenarios, 2, max_trials=0, **opts)
                self.assertLess(initial["lower"], 6)
                self.assertGreaterEqual(initial["upper"], 6)
                model_id = initial["model_id"]
                opts["expected_model_id"] = model_id
                if inject_failure:
                    dump = list(cp.db.iterdump())
                    with patch("mathos.memory.portfolio_checkpoint.kernel_check_topk",
                               side_effect=TimeoutError("simulated verifier failure")):
                        with self.assertRaises(TimeoutError):
                            cp.step(ctx, scenarios, 2, max_trials=1, **opts)
                    self.assertEqual(list(cp.db.iterdump()), dump)
                cp.close()
                cp = PortfolioCheckpoint(path)
                previous = initial
                for _ in range(4):
                    current = cp.step(ctx, scenarios, 2, max_trials=1, **opts)
                    self.assertGreaterEqual(current["lower"], previous["lower"])
                    self.assertLessEqual(current["upper"], previous["upper"])
                    self.assertLessEqual(current["lower"], 6)
                    self.assertGreaterEqual(current["upper"], 6)
                    previous = current
                    if current["reason"] == "interval_closed":
                        break
                self.assertEqual((previous["lower"], previous["upper"]), (6, 6))
                self.assertEqual(set(previous["selected_records"]), {direct, other})
                dump = list(cp.db.iterdump())
                mem.quarantine(bridge, "withdraw transitive support")
                with self.assertRaises(ValueError):
                    cp.step(ctx, scenarios, 2, **opts)
                self.assertEqual(list(cp.db.iterdump()), dump)
            finally:
                cp.close()
                mem.close()

    def test_simulated_restart_and_atomic_failure(self):
        with patch("mathos.memory.general_theorem.check", side_effect=simulated_check):
            with patch("mathos.memory.portfolio_checkpoint.kernel_check_topk",
                       side_effect=lambda m, k, c, **kw: check_topk_certificate(m, k, c)):
                self._lifecycle("unused", "unused", inject_failure=True)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_restart_and_quarantine(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        self._lifecycle(lean, os.environ["LEAN_PATH"])
