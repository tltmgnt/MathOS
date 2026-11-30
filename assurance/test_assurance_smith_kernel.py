"""Optional pinned kernel controls for Smith diagonal quotient refinement.

Requires exact #509 checkout and trusted Mathlib. Skips and unexecuted
candidate declarations are not evidence of formal verification.
"""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from mathos.memory import mathlib_adapter as ml
from mathos.research.lean_first import _parse_axioms

ROOT = Path(__file__).resolve().parents[1]
CORE = "55c9c1306bac10ad4593ab5adbf57f90f515882b"
REFERENCE = """
theorem assurance_smith_reference {n : Nat} (d x y : Fin n → Int) :
    (∀ i, x i % d i = y i % d i) ↔
      ∃ z : Fin n → Int, ∀ i, y i = x i + d i * z i := by
  constructor
  · intro h
    have he : MathOS.Assurance.Smith.normal d x =
        MathOS.Assurance.Smith.normal d y := funext h
    obtain ⟨z, hz⟩ := (MathOS.Assurance.Smith.diagonal_fiber d x y).mp he
    refine ⟨z, ?_⟩
    intro i
    have hi := hz i
    omega
  · rintro ⟨z, hz⟩ i
    have he : ∃ z : Fin n → Int, ∀ i, y i - x i = d i * z i := by
      refine ⟨z, ?_⟩
      intro j
      have hj := hz j
      omega
    exact congrFun ((MathOS.Assurance.Smith.diagonal_fiber d x y).mpr he) i

#print axioms assurance_smith_reference
"""


@unittest.skipUnless(os.getenv("MATHOS_SMITH_ROOT") and os.getenv("MATHOS_MATHLIB_ROOT"),
                     "requires exact Smith source and pinned trusted Mathlib")
class SmithKernelAssurance(unittest.TestCase):
    def source(self):
        raw = (Path(os.environ["MATHOS_SMITH_ROOT"]) / "formal/SmithBasis.lean").read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.assertEqual(blob, CORE)
        candidate = (ROOT / "formal/assurance/SmithDiagonalQuotient.lean").read_text(encoding="utf-8")
        self.assertTrue(candidate.startswith("import Mathlib\n"))
        return raw.decode() + "\n" + candidate.removeprefix("import Mathlib\n")

    def run_source(self, source):
        root, before = ml._environment(os.environ["MATHOS_MATHLIB_ROOT"], 180)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "Check.lean"
            p.write_text(source, encoding="utf-8")
            r = ml._run(["lake", "env", "lean", "-DwarningAsError=true", str(p)], root, 180)
            self.assertEqual(p.read_text(encoding="utf-8"), source)
        _, after = ml._environment(root, 180)
        self.assertEqual(before, after)
        return r

    def test_exact_reference_and_axioms(self):
        p = self.run_source(self.source() + REFERENCE)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for name in ("sound", "transport", "kernel_transport"):
            _parse_axioms(p.stdout, "MathOS.SmithBasis." + name)
        for name in ("free_coordinate", "diagonal_fiber",
                     "core_accepts_nondivisible", "core_accepts_nondiagonal"):
            _parse_axioms(p.stdout, "MathOS.Assurance.Smith." + name)
        _parse_axioms(p.stdout, "assurance_smith_reference")

    def test_substituted_reference_rejected(self):
        source = self.source()
        good = self.run_source(source + REFERENCE)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        wrong = REFERENCE.replace("y i = x i + d i * z i := by",
                                  "y i = x i := by")
        self.assertNotEqual(wrong, REFERENCE)
        self.assertNotEqual(self.run_source(source + wrong).returncode, 0)


if __name__ == "__main__":
    unittest.main()
