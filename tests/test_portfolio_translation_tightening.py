import itertools
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mathos.memory.portfolio_kernel_model import compile_model, check_certificate
from mathos.memory.portfolio_tightening import tighten_certificates
from mathos.memory.portfolio_selection import select_portfolio
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def rid(n):
    return format(n, "064x")


def fixture():
    a, b, c, x = map(rid, range(1, 5))
    return ({a: [a, x], b: [b], c: [c, x]},
            {"base": ([], 1), "shared": ([x], 4),
             "left": ([a, b], 3), "right": ([c], 2)})


class TranslationTighteningTests(unittest.TestCase):
    def test_monotone_intervals_and_exact_oracle(self):
        roots = list(map(rid, range(1, 4)))
        x = rid(4)
        for flags in itertools.product((0, 1), repeat=3):
            supports = {r: [r, x] if flag else [r]
                        for r, flag in zip(roots, flags)}
            scenarios = {"base": ([], 1), "shared": ([x], 4),
                         "pair": (roots[:2], 3)}
            model = compile_model(supports, scenarios)
            for k in range(4):
                optimum = select_portfolio(supports, scenarios, k)["score"]
                for chosen in itertools.combinations(model["routes"], k):
                    report = tighten_certificates(model, k, list(chosen))
                    for lo, hi in report["history"]:
                        self.assertLessEqual(lo, optimum)
                        self.assertGreaterEqual(hi, optimum)
                    for a, b in zip(report["history"], report["history"][1:]):
                        self.assertLessEqual(a[0], b[0])
                        self.assertGreaterEqual(a[1], b[1])
                    for cert in report["certificates"]:
                        self.assertTrue(check_certificate(model, k, cert))

    def test_improvement_and_trial_limits(self):
        supports, scenarios = fixture()
        model = compile_model(supports, scenarios)
        result = tighten_certificates(model, 2, [0], max_trials=32)
        self.assertEqual(result["lower"], 10)
        self.assertEqual(result["upper"], 10)
        self.assertEqual(result["reason"], "interval_closed")
        initial = tighten_certificates(model, 2, [0], max_trials=0)
        self.assertEqual(initial["trials"], 0)
        self.assertLess(initial["lower"], result["lower"])
        with self.assertRaises(ValueError):
            tighten_certificates(model, 2, [0, 0])
        with self.assertRaises(ResourceLimitError):
            tighten_certificates(model, 2, [0], limits=Limits(max_nodes=2))

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_lean_translation_cross_language(self):
        self.assertIsNotNone(shutil.which("lean"))
        roots = list(map(rid, range(1, 4)))
        x = rid(4)
        record_ids = {r: i for i, r in enumerate(roots + [x])}
        lines = ["import PortfolioModelTranslation",
                 "open PortfolioModelTranslation"]
        expected = []
        for flags in itertools.product((0, 1), repeat=3):
            supports = {r: [r, x] if flag else [r]
                        for r, flag in zip(roots, flags)}
            scenarios = {"base": ([], 1), "shared": ([x], 4),
                         "pair": (roots[:2], 3)}
            model = compile_model(supports, scenarios)
            def ns(values):
                return "[" + ", ".join(str(v) for v in values) + "]"
            clauses = " ".join(
                "| " + str(i) + " => " + ns([record_ids[r] for r in supports[root]])
                for i, root in enumerate(roots))
            function = "(fun | " + clauses[2:] + " | _ => [])"
            for name, row in zip(model["scenario_names"], model["scenarios"]):
                removed, weight = scenarios[name]
                lines.append("#eval (compileScenario [0, 1, 2] " + function +
                             " " + ns([record_ids[r] for r in removed]) +
                             " " + str(weight) + ").live")
                expected.append(ns(row["live"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Translation.lean"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            result = subprocess.run(["lean", str(path)], check=True,
                                    text=True, capture_output=True, timeout=60)
        self.assertEqual(result.stdout.splitlines(), expected)
