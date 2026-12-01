import itertools
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mathos.memory.portfolio_kernel_model import (
    check_certificate, compile_model, lean_check_expression, make_certificate)
from mathos.memory.portfolio_selection import select_portfolio
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


def fixture():
    a, b, c, shared = map(rid, range(1, 5))
    return ({a: [a, shared], b: [b, shared], c: [c]},
            {"base": ([], 1), "shared": ([shared], 4),
             "left": ([a, b], 3), "right": ([c], 2)})


class KernelModelTests(unittest.TestCase):
    def test_translation_and_all_feasible_certificates(self):
        supports, scenarios = fixture()
        model = compile_model(supports, scenarios)
        self.assertEqual(model["root_ids"], sorted(supports))
        for k in range(4):
            optimum = select_portfolio(supports, scenarios, k)["score"]
            for size in range(k + 1):
                for subset in itertools.combinations(model["routes"], size):
                    cert = make_certificate(model, k, list(subset))
                    self.assertTrue(check_certificate(model, k, cert))
                    expected = sum(weight for removed, weight in scenarios.values()
                                   if any(set(supports[model["root_ids"][r]])
                                          .isdisjoint(removed) for r in subset))
                    self.assertEqual(cert["lower"], expected)
                    self.assertLessEqual(cert["lower"], optimum)
                    self.assertGreaterEqual(cert["upper"], optimum)

    def test_reject_bad_arithmetic_and_input(self):
        supports, scenarios = fixture()
        model = compile_model(supports, scenarios)
        cert = make_certificate(model, 1, [0])
        self.assertFalse(check_certificate(model, 1,
                         {**cert, "lower": cert["lower"] + 1}))
        self.assertFalse(check_certificate(model, 1,
                         {**cert, "cap": 0, "upper": cert["lower"]}))
        self.assertFalse(check_certificate(model, 1,
                         {**cert, "upper": cert["upper"] + 1}))
        with self.assertRaises(ValueError):
            make_certificate(model, 1, [99])
        with self.assertRaises(ResourceLimitError):
            compile_model(supports, scenarios, limits=Limits(max_work=1))
        with self.assertRaises(ResourceLimitError):
            check_certificate(model, 1, cert, limits=Limits(max_work=1))

    @unittest.skipUnless(os.environ.get("MATHOS_TEST_LEAN") == "1",
                         "pinned Lean verification is opt-in")
    def test_cross_language_checker(self):
        self.assertIsNotNone(shutil.which("lean"), "Lean required in CI")
        supports, scenarios = fixture()
        model = compile_model(supports, scenarios)
        empty = compile_model({}, {})
        cases = []
        for m, k, chosen in [(model, 0, []), (model, 1, [0]),
                             (model, 2, [1, 2]), (empty, 4, [])]:
            cert = make_certificate(m, k, chosen)
            cases.extend((m, k, candidate) for candidate in
                         [cert, {**cert, "upper": cert["upper"] + 1},
                          {**cert, "cap": cert["cap"] + 1,
                           "upper": cert["lower"] + k * (cert["cap"] + 1)}])
        source = "import PortfolioExecutableCertificate\n" + "\n".join(
            "#eval " + lean_check_expression(m, k, c) for m, k, c in cases)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Check.lean"
            path.write_text(source, encoding="utf-8")
            run = subprocess.run(["lean", str(path)], check=True,
                                 capture_output=True, text=True, timeout=60)
        actual = run.stdout.splitlines()
        expected = ["true" if check_certificate(m, k, c) else "false"
                    for m, k, c in cases]
        self.assertEqual(actual, expected)
