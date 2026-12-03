"""Regression contracts for relocated research subpackages."""
import ast
import importlib
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ResearchNamespaceTests(unittest.TestCase):
    def test_relocated_subpackages_have_no_old_source_files(self):
        for name in ("verify", "millennium_omega", "proof_analysis", "memory"):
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

    def test_canonical_memory_imports(self):
        for name in ("store", "registry", "theorem_memory", "research_cli"):
            mod = importlib.import_module("remetheon.memory." + name)
            self.assertEqual(mod.__package__, "remetheon.memory")

    def test_no_active_legacy_memory_imports(self):
        old = "math" + "os"
        prefix = old + ".memory"
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "*.py"], cwd=ROOT
        ).decode().split("\0")
        failures = []
        for path in filter(None, paths):
            if path.split("/")[0] not in (old, "remetheon", "remetheonx", "tests", "scripts", "apps"):
                continue
            source = (ROOT / path).read_text(encoding="utf-8")
            if old not in source or "memory" not in source:
                continue
            for node in ast.walk(ast.parse(source, filename=path)):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module or ""]
                    if node.module == old and any(a.name == "memory" for a in node.names):
                        names.append(prefix)
                else:
                    continue
                if any(n == prefix or n.startswith(prefix + ".") for n in names):
                    failures.append(f"{path}:{node.lineno}")
        self.assertEqual(failures, [], "Unmigrated active memory imports")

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
