import itertools
import os
import shutil
import unittest

from mathos.memory.portfolio_branch_pruning import (
    branch_search, check_branch_certificate, kernel_branch_search,
    kernel_check_branch, make_branch_certificate)
from mathos.memory.portfolio_kernel_model import compile_model
from mathos.memory.portfolio_selection import select_portfolio
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def fixture(flags):
    roots = [format(i, "064x") for i in range(1, 4)]
    shared = format(4, "064x")
    supports = {r: [r, shared] if f else [r] for r, f in zip(roots, flags)}
    scenarios = {"base": ([], 1), "shared": ([shared], 4),
                 "pair": (roots[:2], 3), "right": ([roots[2]], 2)}
    return supports, scenarios


class BranchPruningTests(unittest.TestCase):
    def test_exact_oracle_and_truncated_intervals(self):
        for flags in itertools.product((0, 1), repeat=3):
            supports, scenarios = fixture(flags)
            model = compile_model(supports, scenarios)
            for k in range(5):
                optimum = select_portfolio(supports, scenarios, k)["score"]
                for cap in (0, 1, 3, 64):
                    report = branch_search(model, k, verify=check_branch_certificate,
                                           max_nodes=cap)
                    self.assertLessEqual(report["lower"], optimum)
                    self.assertGreaterEqual(report["upper"], optimum)
                    self.assertEqual(report["verified_bounds"],
                                     report["pruned"] + report["frontier_size"])
                    if cap == 64:
                        self.assertEqual((report["lower"], report["upper"]),
                                         (optimum, optimum))

    def test_pruning_and_fail_closed(self):
        model = {"routes": [0, 1, 2],
                 "scenarios": [{"weight": 8, "live": [0, 1, 2]}]}
        report = branch_search(model, 1, verify=check_branch_certificate)
        self.assertEqual((report["lower"], report["upper"]), (8, 8))
        self.assertEqual(report["expanded"], 3)
        self.assertEqual(report["pruned"], 2)
        cert = make_branch_certificate(model, 1, [], [0, 1, 2])
        self.assertFalse(check_branch_certificate(model, 1, {**cert, "upper": 7}))
        with self.assertRaises(ValueError):
            branch_search(model, 1, verify=lambda *args: False)
        with self.assertRaises(ResourceLimitError):
            branch_search(model, 1, verify=check_branch_certificate,
                          limits=Limits(max_work=1))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_actual_kernel_pruning(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        imports = os.environ["LEAN_PATH"]
        model = {"routes": [0, 1, 2],
                 "scenarios": [{"weight": 8, "live": [0, 1, 2]}]}
        report = kernel_branch_search(model, 1, lean_executable=lean, lean_path=imports)
        self.assertEqual((report["lower"], report["upper"]), (8, 8))
        self.assertEqual(report["verified_bounds"], 2)
        cert = make_branch_certificate(model, 1, [], [0, 1, 2])
        self.assertFalse(kernel_check_branch(model, 1, {**cert, "upper": 7},
                         lean_executable=lean, lean_path=imports))
