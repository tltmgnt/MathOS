import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from remetheon.agents import MultiAgentRemetheon
from remetheon.core import Remetheon
from remetheon.math_engine import MathEngine
from remetheon.ai_engine import AIEngine

ROOT = Path(__file__).resolve().parents[1]


class CanonicalCoreTests(unittest.TestCase):
    def test_exact_solver_and_core(self):
        for problem, expected in (("2x+5=13", "4"), ("3x=1", "1/3"),
                                  ("0x=0", "Infinitely many solutions")):
            with self.subTest(problem=problem):
                self.assertEqual(MathEngine().solve_linear(problem)["answer"], expected)
                self.assertEqual(MultiAgentRemetheon().solve(problem)["answer"], expected)
                result = Remetheon().solve(problem, domain="mathematics")
                self.assertEqual(result.answer, expected)
                self.assertEqual(result.verification_status, "verified")

    def test_bridge_identity(self):
        old = "math" + "os"
        for name in ("math_engine", "agents", "core", "ai_engine", "cli", "web"):
            self.assertIs(importlib.import_module(old + "." + name),
                          importlib.import_module("remetheon." + name))
        self.assertIs(getattr(importlib.import_module(old + ".core"), "Math" + "OS"), Remetheon)

    def test_new_model_setting_precedence(self):
        with patch.dict(os.environ, {"REMETHEON_AI_MODEL":"new", "MATH" + "OS_AI_MODEL":"old"}, clear=True):
            self.assertEqual(AIEngine().model, "new")
        with patch.dict(os.environ, {"MATH" + "OS_AI_MODEL":"old"}, clear=True):
            self.assertEqual(AIEngine().model, "old")

    def test_offline_cli(self):
        env = dict(os.environ)
        env.pop("OPENAI_API_KEY", None)
        result = subprocess.run([sys.executable, "-m", "remetheon.cli", "2x+5=13"],
                                cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=20)
        self.assertEqual(json.loads(result.stdout)["answer"], "4")


if __name__ == "__main__":
    unittest.main()
