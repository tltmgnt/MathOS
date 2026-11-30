"""Candidate independent exact-source Lean audit for the #531 stack.

Requires a trusted pinned Lean 4.14.0 executable and RECURSIVE_GAP_ROOT.
A skip or unexecuted test is not kernel evidence.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from mathos.research.lean_first import _lean_executable, _parse_axioms

ROOT = Path(__file__).resolve().parents[1]
BLOB = "51cc2b995a49dcbbe849d2ff7ddf6c6686faa36f"
REFERENCE = """
open RecursiveGapPlanning MathOS.Assurance.Recursive
theorem assurance_replacement_reference {α : Type}
    (leaf seed : α → Prop) [DecidablePred leaf]
    (rule : List α → α → Prop)
    (hs : ∀ a, seed a → leaf a)
    (hr : ∀ ps a, rule ps a → ¬ leaf a)
    (xs : List α) (ho : ∀ a, a ∉ xs → leaf a) (a : α) :
    Replacement leaf seed rule xs.length a ↔ Closure seed rule a :=
  replacement_complete leaf seed rule hs hr xs ho a
#print axioms assurance_replacement_reference
#print axioms RecursiveGapPlanning.sound
#print axioms RecursiveGapPlanning.grounded_add
#print axioms RecursiveGapPlanning.common_round
#print axioms RecursiveGapPlanning.closure_seed
"""


@unittest.skipUnless(os.getenv("RECURSIVE_GAP_ROOT") and os.getenv("MATHOS_TEST_LEAN") == "1",
                     "requires exact research source and trusted pinned Lean")
class RecursiveKernelAssurance(unittest.TestCase):
    def source(self):
        raw = (Path(os.environ["RECURSIVE_GAP_ROOT"]) / "formal/RecursiveGapPlanning.lean").read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.assertEqual(blob, BLOB)
        bridge = (ROOT / "formal/assurance/RecursiveReplacement.lean").read_text(encoding="utf-8")
        return raw.decode() + "\n" + bridge + "\n"

    def run_source(self, source):
        lean, _ = _lean_executable(None)
        if os.path.sep in lean:
            lean = os.path.abspath(lean)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Check.lean"
            path.write_text(source, encoding="utf-8")
            p = subprocess.run([lean, "-DwarningAsError=true", str(path)],
                               cwd=tmp, capture_output=True, text=True, timeout=180,
                               env={k:v for k,v in os.environ.items()
                                    if k not in ("LEAN_PATH", "LEAN_SRC_PATH")})
            self.assertEqual(path.read_text(encoding="utf-8"), source)
        return p

    def test_exact_reference_and_named_axioms(self):
        p = self.run_source(self.source() + REFERENCE)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        original = ("sound", "grounded_add", "common_round", "closure_seed",
                    "closure_closed", "closure_least", "stable_round_complete",
                    "covers_pruning", "covers_join", "covers_residual",
                    "residual_cost_lower", "shortest_drop", "tally_bound",
                    "tally_mono", "tally_strict", "finite_stabilization",
                    "grounded_unroll", "covers_premises", "covers_family_round",
                    "antichain_unique", "bounded_family_semantics")
        for name in original:
            _parse_axioms(p.stdout, "RecursiveGapPlanning." + name)
        for name in ("replacement_grounded", "replacement_complete"):
            _parse_axioms(p.stdout, "MathOS.Assurance.Recursive." + name)
        _parse_axioms(p.stdout, "assurance_replacement_reference")

    def test_substituted_reference_rejected(self):
        src = self.source()
        good = self.run_source(src + REFERENCE)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        wrong = REFERENCE.replace("↔ Closure seed rule a :=", "↔ ¬ Closure seed rule a :=")
        self.assertNotEqual(wrong, REFERENCE)
        self.assertNotEqual(self.run_source(src + wrong).returncode, 0)


if __name__ == "__main__":
    unittest.main()
