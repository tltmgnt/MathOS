import os
import tempfile
import unittest

from remetheon.memory.mathlib_adapter import check, contract, MATHLIB_REV
from remetheon.memory.universal_ir import obligation


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes) - 1}


def commutative_goal(type_name):
    return graph(
        {"op": "const", "name": type_name},
        {"op": "var", "binder": 0},
        {"op": "var", "binder": 1},
        {"op": "const", "name": "HAdd.hAdd"},
        {"op": "app", "fn": 3, "args": [1, 2]},
        {"op": "app", "fn": 3, "args": [2, 1]},
        {"op": "eq", "left": 4, "right": 5},
        {"op": "forall", "binder": 1, "domain": 0, "body": 6},
        {"op": "forall", "binder": 0, "domain": 0, "body": 7},
    )


def commutative_proof(type_name):
    return graph(
        {"op": "const", "name": type_name},
        {"op": "var", "binder": 0}, {"op": "var", "binder": 1},
        {"op": "const", "name": "add_comm"},
        {"op": "app", "fn": 3, "args": [1, 2]},
        {"op": "lambda", "binder": 1, "domain": 0, "body": 4},
        {"op": "lambda", "binder": 0, "domain": 0, "body": 5},
    )


class MathlibTests(unittest.TestCase):
    def test_profile_and_policy(self):
        real = commutative_goal("Real")
        self.assertIn(MATHLIB_REV, contract(real)["profile"])
        self.assertEqual(contract(real), contract(dict(real)))
        with self.assertRaises(ValueError):
            obligation(real)
        with self.assertRaises(ValueError):
            contract(graph({"op": "const", "name": "sorryAx"}))
        with self.assertRaises(ValueError):
            check(real, mathlib_root=".", strategy="ring\naxiom fake : False")

    def test_generated_zero_bridge_preserves_contract(self):
        from remetheon.memory.mathlib_adapter import _normalize_real_zero, _generated_source
        g = graph({"op": "const", "name": "Real"},
                  {"op": "const", "name": "Nat.cast"},
                  {"op": "nat", "value": 0},
                  {"op": "app", "fn": 1, "args": [2]},
                  {"op": "ascribe", "left": 3, "right": 0},
                  {"op": "eq", "left": 4, "right": 4})
        goal = contract(g)["goal"]
        normalized = _normalize_real_zero(goal)
        self.assertNotEqual(normalized, goal)
        self.assertEqual(normalized, "((0 : ℝ) = (0 : ℝ))")
        source = _generated_source(goal, "by rfl")
        self.assertIn("theorem checked : " + goal, source)
        self.assertIn("private theorem generated : " + normalized, source)
        self.assertIn("simpa only [Nat.cast_zero] using generated", source)
        self.assertIn("set_option warningAsError true", source)
        self.assertIn("set_option linter.unusedTactic false in", source)
        from remetheon.memory.mathlib_adapter import _source
        # Ordinary proof terms still use the strict source path.
        ordinary = _source(contract(commutative_goal("Real"))["goal"],
                           commutative_proof("Real"), None)
        self.assertNotIn("linter.unusedTactic false", ordinary)
        arithmetic = _source(goal, None, "normalize_numbers")
        self.assertIn("set_option linter.unusedTactic false in", arithmetic)
        self.assertIn("#print axioms MathOSUMIR.checked", arithmetic)
        # Operator identities can quantify unused coordinates; only the
        # generated declaration gets the scoped style-linter exceptions.
        ring = _source(contract(commutative_goal("Rat"))["goal"], None, "ring")
        self.assertIn("set_option linter.unusedVariables false in", ring)
        self.assertIn("set_option warningAsError true", ring)
        self.assertIn("#print axioms MathOSUMIR.checked", ring)
        linear = _source(contract(commutative_goal("Rat"))["goal"], None, "linear_arithmetic")
        self.assertIn("norm_num at * <;> linarith", linear)
        self.assertIn("set_option warningAsError true", linear)
        self.assertIn("#print axioms MathOSUMIR.checked", linear)

    def test_unused_binder_source_keeps_strict_kernel_policy(self):
        from remetheon.memory.mathlib_adapter import _source
        goal = graph(
            {"op": "const", "name": "Nat"},
            {"op": "nat", "value": 0},
            {"op": "eq", "left": 1, "right": 1},
            {"op": "forall", "binder": 0, "domain": 0, "body": 2},
        )
        proof = graph(
            {"op": "const", "name": "Nat"},
            {"op": "nat", "value": 0},
            {"op": "const", "name": "Eq.refl"},
            {"op": "app", "fn": 2, "args": [1]},
            {"op": "lambda", "binder": 0, "domain": 0, "body": 3},
        )
        for term, strategy in ((proof, None), (None, "intro_reflexivity")):
            source = _source(contract(goal)["goal"], term, strategy)
            self.assertIn("set_option linter.unusedVariables false in\n"
                          "theorem checked : " + contract(goal)["goal"], source)
            self.assertIn("set_option warningAsError true", source)
            self.assertIn("set_option autoImplicit false", source)
            self.assertNotIn("linter.unusedTactic false", source)
            self.assertIn("#print axioms MathOSUMIR.checked", source)
            if os.getenv("MATHOS_MATHLIB_ROOT"):
                result = check(goal, mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"],
                               proof_term=term, strategy=strategy)
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(result["id"], contract(goal)["id"])

    def test_unavailable_is_not_refutation(self):
        with tempfile.TemporaryDirectory() as path:
            result = check(commutative_goal("Real"), mathlib_root=path, strategy="ring")
        self.assertEqual(result["status"], "unavailable")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"), "requires pinned Mathlib")
    def test_library_reuse_and_symbolic_proofs(self):
        root = os.environ["MATHOS_MATHLIB_ROOT"]
        for name in ("Real", "Complex", "Rat"):
            goal = commutative_goal(name)
            for kwargs in ({"strategy": "ring"}, {"proof_term": commutative_proof(name)}):
                result = check(goal, mathlib_root=root, **kwargs)
                self.assertEqual(result["status"], "kernel_checked", result)
                self.assertEqual(result["mathlib_revision"], MATHLIB_REV)
                self.assertEqual(result["id"], contract(goal)["id"])
        false = graph({"op": "const", "name": "False"})
        rejected = check(false, mathlib_root=root, proof_term=commutative_proof("Real"))
        self.assertEqual(rejected["status"], "rejected", rejected)
        rejected = check(false, mathlib_root=root, strategy="normalize_numbers")
        self.assertEqual(rejected["status"], "rejected", rejected)
        unused_binder = graph(
            {"op": "const", "name": "Nat"},
            {"op": "var", "binder": 0},
            {"op": "nat", "value": 1},
            {"op": "nat", "value": 1},
            {"op": "eq", "left": 2, "right": 3},
            {"op": "forall", "binder": 0, "domain": 0, "body": 4},
        )
        checked = check(unused_binder, mathlib_root=root, strategy="ring")
        self.assertEqual(checked["status"], "kernel_checked", checked)


if __name__ == "__main__":
    unittest.main()
