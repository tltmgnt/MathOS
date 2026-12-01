import itertools
import os
import shutil
import subprocess
import tempfile
import unittest

from mathos.memory.portfolio_kernel_model import compile_model, make_certificate
from mathos.memory.portfolio_selection import select_portfolio
from mathos.memory.portfolio_topk import (
    make_topk_certificate, check_topk_certificate, kernel_check_topk,
    lean_topk_expression)
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


def fixture(flags):
    roots = list(map(rid, range(1, 4)))
    x = rid(4)
    supports = {r: [r, x] if f else [r] for r, f in zip(roots, flags)}
    scenarios = {"base": ([], 1), "shared": ([x], 4),
                 "pair": (roots[:2], 3), "right": ([roots[2]], 2)}
    return supports, scenarios


class TopKCertificateTests(unittest.TestCase):
    def test_all_small_subsets_and_exact_optima(self):
        for flags in itertools.product((0, 1), repeat=3):
            supports, scenarios = fixture(flags)
            model = compile_model(supports, scenarios)
            for k in range(5):
                optimum = select_portfolio(supports, scenarios, k)["score"]
                for size in range(min(k, 3) + 1):
                    for chosen in itertools.combinations(model["routes"], size):
                        cert = make_topk_certificate(model, k, list(chosen))
                        old = make_certificate(model, k, list(chosen))
                        self.assertTrue(check_topk_certificate(model, k, cert))
                        self.assertLessEqual(cert["lower"], optimum)
                        self.assertGreaterEqual(cert["upper"], optimum)
                        self.assertLessEqual(cert["upper"], old["upper"])

    def test_strict_improvement_tampering_and_limits(self):
        model = {"routes": [0, 1, 2],
                 "scenarios": [{"weight": 7, "live": [0]},
                               {"weight": 4, "live": [1]},
                               {"weight": 1, "live": [2]}]}
        cert = make_topk_certificate(model, 2, [])
        self.assertEqual((cert["threshold"], cert["upper"]), (4, 11))
        self.assertEqual(make_certificate(model, 2, [])["upper"], 14)
        self.assertFalse(check_topk_certificate(model, 2, {**cert, "upper": 10}))
        self.assertFalse(check_topk_certificate(model, 2, {**cert, "lower": 1}))
        with self.assertRaises(ValueError):
            make_topk_certificate(model, 2, [0, 0])
        with self.assertRaises(ResourceLimitError):
            make_topk_certificate(model, 2, [], limits=Limits(max_work=1))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_runtime_kernel_and_false_equation(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        imports = os.environ["LEAN_PATH"]
        supports, scenarios = fixture((1, 0, 1))
        model = compile_model(supports, scenarios)
        for k, chosen in [(0, []), (2, [0]), (3, [0, 1, 2]), (4, [])]:
            cert = make_topk_certificate(model, k, chosen)
            self.assertTrue(kernel_check_topk(model, k, cert,
                            lean_executable=lean, lean_path=imports))
            bad = {**cert, "upper": cert["upper"] + 1}
            self.assertFalse(kernel_check_topk(model, k, bad,
                             lean_executable=lean, lean_path=imports))
            expr = lean_topk_expression(model, k, bad)
            with tempfile.TemporaryDirectory() as directory:
                from pathlib import Path
                path = Path(directory) / "FalseCheck.lean"
                path.write_text("import PortfolioTopKCertificate\nexample : " +
                                expr + " = false := by decide\n", encoding="utf-8")
                subprocess.run([lean, str(path)], check=True,
                               capture_output=True, text=True, timeout=60)
