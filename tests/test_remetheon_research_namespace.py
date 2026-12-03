"""Regression contract for the two fully relocated research subpackages."""
import importlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ResearchNamespaceTests(unittest.TestCase):
    def test_relocated_subpackages_have_no_old_source_files(self):
        for name in ("verify", "millennium_omega", "proof_analysis"):
            self.assertTrue((ROOT / "remetheon" / name / "__init__.py").is_file())
            self.assertFalse((ROOT / ("math" + "os") / name).exists())

    def test_canonical_verification_imports(self):
        for name in ("rup", "bounded_dpll"):
            mod = importlib.import_module("remetheon.verify." + name)
            self.assertEqual(mod.__package__, "remetheon.verify")

    def test_proof_analysis_namespace(self):
        for name in ("gap_analysis", "research_cost", "tga_engine", "runner"):
            mod = importlib.import_module("remetheon.proof_analysis." + name)
            self.assertEqual(mod.__package__, "remetheon.proof_analysis")

    def test_finite_prover_namespace(self):
        self.assertFalse((ROOT / ("math" + "osx")).exists())
        module = importlib.import_module("remetheonx.autonomy")
        self.assertEqual(module.__package__, "remetheonx")
        self.assertTrue(module.PROGRAMS.is_file())
        self.assertTrue(module.KNOWN.is_file())

    def test_historical_wire_contract_is_unchanged(self):
        framework = importlib.import_module("remetheon.millennium_omega.framework")
        self.assertEqual(framework.SCHEMA, "math" + "os.millennium_omega/1")
        self.assertEqual(framework.__package__, "remetheon.millennium_omega")


if __name__ == "__main__":
    unittest.main()
