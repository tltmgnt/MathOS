"""Optional pinned kernel assurance, requires exact #507 ChainSplit source.

Run explicitly with MATHOS_CHAIN_ROOT and MATHOS_MATHLIB_ROOT; a skipped
test is not formal evidence. The candidate is not part of production code.
"""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from mathos.memory import mathlib_adapter as ml
from mathos.research.lean_first import _parse_axioms

ROOT = Path(__file__).resolve().parents[1]
CORE_BLOB = "d4116bfd3f1da67eee49d32c8779400bcbdc3b87"
REFERENCE = """
namespace MathOS.Assurance
open ChainQuotient

theorem assurance_chain_reference {m n p k : Nat}
    (A : Mat m n) (D : Mat n p) (E F G : Mat n n)
    (U : Mat p n) (S : Mat n m)
    (h : MathOS.ChainSplit.check A D E F G U S = true)
    (x y : Mat n k) (hx : A * x = 0) (hy : A * y = 0) :
    F * x = F * y ↔ ∃ z : Mat p k, x = y + D * z := by
  obtain ⟨_, hs, he, hg, _, hfd, _, _⟩ := MathOS.ChainSplit.sound A D E F G U S h
  exact cycle_fiber A D E F G U S hs he hg hfd x y hx hy

def assurance_chain_quotient {m n p : Nat}
    (A : Mat m n) (D : Mat n p) (E F G : Mat n n)
    (U : Mat p n) (S : Mat n m)
    (h : MathOS.ChainSplit.check A D E F G U S = true) :
    Quot (fun x y : {v : Mat n 1 // A * v = 0} =>
      ∃ z : Mat p 1, x.val = y.val + D * z) ≃
      {v : Mat n 1 // A * v = 0 ∧ F * v = v} := by
  obtain ⟨_, hs, he, hg, _, hfd, _, haf⟩ := MathOS.ChainSplit.sound A D E F G U S h
  exact quotientEquiv A D E F G U S hs he hg hfd haf

-- Check the actual original predicate, not only a duplicate of its equations.
theorem assurance_chain_core_accepts_nonprojection :
    MathOS.ChainSplit.check
      (!![0, 1] : Mat 1 2) (!![1; 0] : Mat 2 1)
      (!![1, 1; 0, 0] : Mat 2 2) (!![0, 1; 0, 0] : Mat 2 2)
      (!![0, 0; 0, 1] : Mat 2 2) (!![1, 1] : Mat 1 2)
      (!![0; 1] : Mat 2 1) = true := by decide

end MathOS.Assurance

#print axioms MathOS.ChainSplit.sound
#print axioms MathOS.ChainSplit.cycle_split
#print axioms MathOS.ChainSplit.boundary_invariance
#print axioms MathOS.Assurance.assurance_chain_reference
#print axioms MathOS.Assurance.assurance_chain_quotient
#print axioms MathOS.Assurance.assurance_chain_core_accepts_nonprojection
"""


@unittest.skipUnless(os.environ.get("MATHOS_CHAIN_ROOT") and os.environ.get("MATHOS_MATHLIB_ROOT"),
                     "requires exact chain source and trusted pinned Mathlib")
class ChainKernelAssurance(unittest.TestCase):
    def source(self):
        raw = (Path(os.environ["MATHOS_CHAIN_ROOT"]) / "formal/ChainSplit.lean").read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.assertEqual(blob, CORE_BLOB, "wrong original ChainSplit source")
        candidate = (ROOT / "formal/assurance/ChainQuotient.lean").read_text(encoding="utf-8")
        self.assertTrue(candidate.startswith("import Mathlib\n"))
        return raw.decode() + "\n" + candidate.removeprefix("import Mathlib\n")

    def run_source(self, source):
        root, before = ml._environment(os.environ["MATHOS_MATHLIB_ROOT"], 180)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "Check.lean"
            p.write_text(source, encoding="utf-8")
            result = ml._run(["lake", "env", "lean", "-DwarningAsError=true", str(p)], root, 180)
            self.assertEqual(p.read_text(encoding="utf-8"), source)
        _, after = ml._environment(root, 180)
        self.assertEqual(before, after)
        return result

    def test_exact_checker_bridge_and_axioms(self):
        p = self.run_source(self.source() + REFERENCE)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        names = ["MathOS.ChainSplit." + n for n in ("sound", "cycle_split", "boundary_invariance")]
        names += ["MathOS.Assurance.ChainQuotient." + n for n in
                  ("split_cycle", "cycle_fiber", "fixed_on_cycles", "quotientEquiv", "core_scope_counterexample")]
        names += ["MathOS.Assurance." + n for n in
                  ("assurance_chain_reference", "assurance_chain_quotient",
                   "assurance_chain_core_accepts_nonprojection")]
        for name in names:
            _parse_axioms(p.stdout, name)

    def test_substituted_proposition_rejected(self):
        original = self.source()
        good = self.run_source(original + REFERENCE)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        wrong = REFERENCE.replace("F * x = F * y ↔ ∃ z : Mat p k, x = y + D * z",
                                  "F * x = F * y ↔ x = y")
        self.assertNotEqual(wrong, REFERENCE)
        self.assertNotEqual(self.run_source(original + wrong).returncode, 0)


if __name__ == "__main__":
    unittest.main()
