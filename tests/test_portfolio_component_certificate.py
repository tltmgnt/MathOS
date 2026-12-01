import itertools
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mathos.memory.portfolio_component_certificate import (
    make_component_certificate, kernel_check_components)
from mathos.memory.portfolio_components import component_optimum
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


class ComponentCertificateTests(unittest.TestCase):
    def test_interval_contains_exact_oracle(self):
        for weights in itertools.product((0, 2), repeat=3):
            model = {"routes": [0, 1, 2], "scenarios": [
                {"weight": w, "live": live}
                for w, live in zip(weights, [[0, 1], [1], [2]])]}
            for k in range(4):
                exact = component_optimum(model, k)["score"]
                loose = make_component_certificate(model, k, max_splits=0)
                refined = make_component_certificate(model, k, max_splits=16)
                self.assertEqual(loose["lower"], exact)
                self.assertGreaterEqual(loose["upper"], refined["upper"])
                self.assertEqual(refined["upper"], exact)

    def test_disconnected_and_resource_failure(self):
        model = {"routes": [0, 1, 2, 3], "scenarios": [
            {"weight": 5, "live": [0, 1]}, {"weight": 4, "live": [2, 3]},
            {"weight": 0, "live": [0, 2]}, {"weight": 99, "live": []}]}
        report = make_component_certificate(model, 2)
        self.assertEqual((report["lower"], report["upper"]), (9, 9))
        self.assertEqual(report["entries"], 6)
        self.assertEqual(len(report["blocks"]), 2)
        with self.assertRaises(ResourceLimitError):
            make_component_certificate(model, 2, limits=Limits(max_work=1))
        with self.assertRaises(ValueError):
            make_component_certificate({"routes": [0], "scenarios": [
                {"weight": 1, "live": [1]}]}, 1)

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_and_cross_component_rejection(self):
        lean = shutil.which("lean")
        self.assertIsNotNone(lean)
        imports = os.environ["LEAN_PATH"]
        model = {"routes": [0, 1], "scenarios": [
            {"weight": 5, "live": [0]}, {"weight": 4, "live": [1]}]}
        for k in (0, 1, 2):
            report = kernel_check_components(model, k, lean_executable=lean,
                                             lean_path=imports)
            self.assertEqual(report["lower"], report["upper"])
        # All local trees are arithmetically valid, but a positive row in
        # block one also survives route 1 from block two.
        source = """import PortfolioComponentCertificate
open PortfolioComponentCertificate
def a : Block := ⟨⟨[0], [⟨5, [0,1]⟩]⟩, [⟨0, .leaf 5 0⟩, ⟨5, .leaf 5 5⟩]⟩
def b : Block := ⟨⟨[1], [⟨4, [1]⟩]⟩, [⟨0, .leaf 4 0⟩, ⟨4, .leaf 4 4⟩]⟩
example : localCheck 1 a = true := by decide
example : localCheck 1 b = true := by decide
example : blocksCheck 1 [a,b] = false := by decide
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Reject.lean"
            path.write_text(source, encoding="utf-8")
            subprocess.run([lean, str(path)], check=True, capture_output=True,
                           text=True, timeout=60)
