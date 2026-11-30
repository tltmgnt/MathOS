"""Independent proposition reference checks for selected #505 schemas.

Unexecuted candidate kernel tests require a full checkout and trusted pinned
Mathlib. Do not interpret skips as evidence. References intentionally use
ordinary named binders/Lean syntax rather than the production graph builder.
"""
import copy
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from mathos.memory import kernel_universal_structures as u
from mathos.memory import kernel_type_adjunctions as a
from mathos.memory import kernel_higher_coherence as h
from mathos.memory import kernel_composition as c
from mathos.memory import mathlib_adapter as ml
from mathos.research.lean_first import _parse_axioms

LEVELS = [0, 1, 2]
SOURCE_BLOBS = {
    "kernel_universal_structures.py": "85bd9d72a5de2255d5b7904b9899890e8c081cde",
    "kernel_type_adjunctions.py": "9da64a85b28c8e7f1d1e3b1015f45d6d5b40f178",
    "kernel_higher_coherence.py": "93277c4b103eacccf8d394d9e6952af8e22598d1",
    "universal_ir.py": "bce644d24412ddac6f048678151b5f9b8a089b83",
    "mathlib_adapter.py": "ff1e60f4b0215dd8c9e0ed3e951fe4fab0007c49",
    "kernel_composition.py": "0b5857a066165e9a5d08161775aa9b9af6b05f1c",
}


def assert_source_identities(test):
    root = Path(ml.__file__).resolve().parent
    for name, expected in SOURCE_BLOBS.items():
        raw = (root / name).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        test.assertEqual(blob, expected, "source identity changed: " + name)


# These are exact reference specifications at the reviewed explicit levels.
# Definitions are reducible so rfl must check the generated proposition itself.
REFERENCES = {
    "equalizer": """
def Reference : Prop :=
  ∀ (X : Type 0) (A : Type 1) (B : Type 2)
    (f g : A → B) (k : X → A),
    (∀ x : X, f (k x) = g (k x)) →
    ∃ m : X → {a : A // f a = g a},
      (∀ x : X, (m x).val = k x) ∧
      (∀ n : X → {a : A // f a = g a},
        (∀ x : X, (n x).val = k x) → n = m)
""",
    "currying": """
def Reference : Prop :=
  ∀ (A : Type 0) (B : Type 1) (C : Type 2),
    ∃ (curry : (A × B → C) → (A → B → C))
      (uncurry : (A → B → C) → (A × B → C)),
      (∀ f, uncurry (curry f) = f) ∧ (∀ g, curry (uncurry g) = g)
""",
    "yoneda_element": """
def Reference : Prop :=
  ∀ (I : Type 0) (H : I → I → Type 1)
    (ident : ∀ i, H i i)
    (comp : ∀ i j k, H i j → H j k → H i k)
    (F : I → Type 2)
    (act : ∀ i j, H i j → F i → F j),
    (∀ i j (p : H i j), comp i i j (ident i) p = p) →
    (∀ i (x : F i), act i i (ident i) x = x) →
    (∀ i j k (p : H i j) (q : H j k) (x : F i),
      act i k (comp i j k p q) x = act j k q (act i j p x)) →
    ∀ (a : I) (y : F a),
    ∃ n : ∀ b, H a b → F b,
      (∀ b d (p : H a b) (q : H b d),
        act b d q (n b p) = n d (comp a b d p q)) ∧
      n a (ident a) = y ∧
      (∀ m : ∀ b, H a b → F b,
        (∀ b d (p : H a b) (q : H b d),
          act b d q (m b p) = m d (comp a b d p q)) →
        m a (ident a) = y → m = n)
""",
    "adjunction_triangles": """
def Reference : Prop :=
  ∀ (I J : Type 0) (H : I → I → Type 1) (K : J → J → Type 2)
    (L : I → J) (R : J → I)
    (lm : ∀ x x', H x x' → K (L x) (L x'))
    (rm : ∀ y y', K y y' → H (R y) (R y'))
    (hi : ∀ x, H x x) (ki : ∀ y, K y y)
    (hc : ∀ x x' x'', H x x' → H x' x'' → H x x'')
    (kc : ∀ y y' y'', K y y' → K y' y'' → K y y'')
    (phi : ∀ x y, K (L x) y → H x (R y))
    (psi : ∀ x y, H x (R y) → K (L x) y),
    (∀ x y (f : K (L x) y), psi x y (phi x y f) = f) →
    (∀ x y (f : H x (R y)), phi x y (psi x y f) = f) →
    (∀ x x' (f : H x x'), hc x x' x' f (hi x') = f) →
    (∀ y y' (f : K y y'), kc y y y' (ki y) f = f) →
    (∀ x x' y (f : H x x') (g : H x' (R y)),
      psi x y (hc x x' (R y) f g) =
        kc (L x) (L x') y (lm x x' f) (psi x' y g)) →
    (∀ x y y' (f : K (L x) y) (g : K y y'),
      phi x y' (kc (L x) y y' f g) =
        hc x (R y) (R y') (phi x y f) (rm y y' g)) →
    (∀ x, kc (L x) (L (R (L x))) (L x)
      (lm x (R (L x)) (phi x (L x) (ki (L x))))
      (psi (R (L x)) (L x) (hi (R (L x)))) = ki (L x)) ∧
    (∀ y, hc (R y) (R (L (R y))) (R y)
      (phi (R y) (L (R y)) (ki (L (R y))))
      (rm (L (R y)) y (psi (R y) y (hi (R y)))) = hi (R y))
""",
    "horizontal_interchange": """
def Reference : Prop :=
  ∀ (P : Type 0 → Type 1) (Q R : Type 0 → Type 2)
    (pm : ∀ A B : Type 0, (A → B) → P A → P B)
    (qm : ∀ A B : Type 0, (A → B) → Q A → Q B)
    (beta : ∀ A : Type 0, P A → Q A)
    (gamma : ∀ A : Type 0, Q A → R A),
    (∀ (A B C : Type 0) (f : A → B) (g : B → C) (x : P A),
      pm A C (fun a => g (f a)) x = pm B C g (pm A B f x)) →
    (∀ (A B : Type 0) (f : A → B) (x : P A),
      qm A B f (beta A x) = beta B (pm A B f x)) →
    ∀ (A B C : Type 0) (f : A → B) (g : B → C) (x : P A),
      gamma C (beta C (pm A C (fun a => g (f a)) x)) =
      gamma C (qm B C g (beta B (pm A B f x)))
""",
    "state_monad": """
def Reference : Prop :=
  ∀ (A : Type 0) (B : Type 1) (C S : Type 2) (p : A → C),
    (∀ (x : A) (f : A → S → B × S),
      (fun s : S => f x s) = f x) ∧
    (∀ (m : S → B × S),
      (fun s : S => ((m s).1, (m s).2)) = m) ∧
    (∀ (m : S → A × S) (f : A → S → B × S) (g : B → S → C × S),
      (fun s : S => g (f (m s).1 (m s).2).1 (f (m s).1 (m s).2).2) =
      (fun s : S => (fun a t => g (f a t).1 (f a t).2) (m s).1 (m s).2)) ∧
    (∀ x : A, (fun s : S => (p x, s)) = (fun s : S => (p x, s)))
""",
}


class CategoricalRecipeControls(unittest.TestCase):
    def test_all_twenty_exact_binding_and_substitution(self):
        assert_source_identities(self)
        ids = set()
        for mod in (u, a, h):
            for kind in mod.KINDS:
                graph, recipe = mod.goal(kind, LEVELS), mod.recipe(kind, LEVELS)
                claim = ml.contract(graph)
                ids.add(claim["id"])
                self.assertTrue(c.translate(graph, recipe, []).startswith("by"))
                wrong = copy.deepcopy(graph)
                wrong["nodes"].append({"op": "const", "name": "True"})
                wrong["root"] = len(wrong["nodes"]) - 1
                self.assertNotEqual(ml.contract(wrong)["id"], claim["id"])
                with self.assertRaises(ValueError):
                    c.translate(wrong, recipe, [])
                with self.assertRaises(ValueError):
                    c.translate(graph, mod.recipe(kind, [0,0,0]), [])
                # Even an unreachable node changes the exact graph identity.
                extra = copy.deepcopy(graph)
                extra["nodes"].append({"op": "nat", "value": 0})
                self.assertEqual(ml.contract(extra)["goal"], claim["goal"])
                self.assertNotEqual(ml.contract(extra)["id"], claim["id"])
                with self.assertRaises(ValueError):
                    c.translate(extra, recipe, [])
        self.assertEqual(len(ids), 20)


@unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"), "requires pinned Mathlib")
class CategoricalReferenceKernel(unittest.TestCase):
    def run_source(self, source):
        root, before = ml._environment(os.environ["MATHOS_MATHLIB_ROOT"], 180)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Check.lean"
            path.write_text(source, encoding="utf-8")
            result = ml._run(["lake", "env", "lean", str(path)], root, 180)
            self.assertEqual(path.read_text(encoding="utf-8"), source)
        _, after = ml._environment(root, 180)
        self.assertEqual(before, after)
        return result

    def source(self, kind):
        assert_source_identities(self)
        mod = next(m for m in (u,a,h) if kind in m.KINDS)
        graph = mod.goal(kind, LEVELS)
        goal = ml.contract(graph)["goal"]
        generated = ml._generated_source(goal, c.translate(graph, mod.recipe(kind, LEVELS), []))
        return generated, goal

    def test_independent_exact_references(self):
        for kind, reference in REFERENCES.items():
            with self.subTest(kind=kind):
                generated, goal = self.source(kind)
                source = generated + reference + (
                    "\ntheorem assurance_statement : (" + goal + ") = Reference := rfl\n"
                    "theorem assurance_proof : Reference := MathOSUMIR.checked\n"
                    "#print axioms assurance_statement\n#print axioms assurance_proof\n")
                result = self.run_source(source)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for name in ("MathOSUMIR.checked", "assurance_statement", "assurance_proof"):
                    _parse_axioms(result.stdout, name)

    def test_wrong_reference_rejected(self):
        generated, goal = self.source("equalizer")
        good = generated + REFERENCES["equalizer"] + (
            "\ntheorem assurance_statement : (" + goal + ") = Reference := rfl\n")
        p = self.run_source(good)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        wrong = good.replace(" = Reference := rfl", " = (¬ Reference) := rfl")
        self.assertNotEqual(wrong, good)
        self.assertNotEqual(self.run_source(wrong).returncode, 0)


if __name__ == "__main__":
    unittest.main()
