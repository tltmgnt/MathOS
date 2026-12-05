import os
import unittest

from remetheon.memory.universal_ir import render, obligation
from remetheon.memory.general_theorem import check, search


def graph(*nodes):
    return {"nodes": list(nodes), "root": len(nodes) - 1}


IDENTITY = graph(
    {"op": "prop"}, {"op": "var", "binder": 0},
    {"op": "arrow", "left": 1, "right": 1},
    {"op": "forall", "binder": 0, "domain": 0, "body": 2},
)
IDENTITY_PROOF = graph(
    {"op": "prop"}, {"op": "var", "binder": 0},
    {"op": "var", "binder": 1},
    {"op": "lambda", "binder": 1, "domain": 1, "body": 2},
    {"op": "lambda", "binder": 0, "domain": 0, "body": 3},
)
NAT_IDENTITY = graph(
    {"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
    {"op": "const", "name": "Nat.add"}, {"op": "nat", "value": 0},
    {"op": "app", "fn": 2, "args": [1, 3]},
    {"op": "eq", "left": 4, "right": 1},
    {"op": "forall", "binder": 0, "domain": 0, "body": 5},
)
TYPE_IDENTITY = graph(
    {"op": "type", "level": 0}, {"op": "var", "binder": 0},
    {"op": "var", "binder": 1},
    {"op": "eq", "left": 2, "right": 2},
    {"op": "forall", "binder": 1, "domain": 1, "body": 3},
    {"op": "forall", "binder": 0, "domain": 0, "body": 4},
)
EXISTS_NAT = graph(
    {"op": "const", "name": "Nat"}, {"op": "var", "binder": 0},
    {"op": "nat", "value": 0}, {"op": "eq", "left": 1, "right": 2},
    {"op": "exists", "binder": 0, "domain": 0, "body": 3},
)
EXISTS_PROOF = graph(
    {"op": "const", "name": "Exists.intro"}, {"op": "nat", "value": 0},
    {"op": "const", "name": "Eq.refl"},
    {"op": "app", "fn": 2, "args": [1]},
    {"op": "app", "fn": 0, "args": [1, 3]},
)


class UMIRTests(unittest.TestCase):
    def test_closed_graph_and_identity(self):
        self.assertEqual(render(IDENTITY), "(∀ (v0 : Prop), (v0 → v0))")
        self.assertEqual(obligation(IDENTITY), obligation(dict(IDENTITY)))
        self.assertNotEqual(obligation(IDENTITY)["id"], obligation(TYPE_IDENTITY)["id"])

    def test_deep_graph(self):
        nodes = [{"op": "const", "name": "True"}]
        for i in range(1, 1501):
            nodes.append({"op": "not", "arg": i - 1})
        self.assertEqual(render({"nodes": nodes, "root": 1500}).count("¬"), 1500)

    def test_invalid_and_injection(self):
        for bad in (
            graph({"op": "var", "binder": 9}),
            graph({"op": "not", "arg": 0}),
            graph({"op": "const", "name": "Nat\naxiom bad : False"}),
            graph({"op": "const", "name": "sorryAx"}),
            graph({"op": "nat", "value": True}),
            graph({"op": "prop", "code": "sorry"}),
        ):
            with self.assertRaises(ValueError):
                render(bad)
        with self.assertRaises(ValueError):
            check(IDENTITY, strategy="sorry")

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_kernel_checked_general_goals(self):
        for goal, proof, tactic in (
            (IDENTITY, IDENTITY_PROOF, None),
            (NAT_IDENTITY, None, "intro_reflexivity"),
            (TYPE_IDENTITY, None, "intro_reflexivity"),
            (EXISTS_NAT, EXISTS_PROOF, None),
        ):
            result = check(goal, proof_term=proof, strategy=tactic)
            self.assertEqual(result["status"], "kernel_checked", result)
            self.assertEqual(result["id"], obligation(goal)["id"])

    @unittest.skipUnless(os.getenv("MATHOS_TEST_LEAN") == "1", "requires pinned Lean")
    def test_wrong_proof_and_search(self):
        false = graph({"op": "const", "name": "False"})
        result = check(false, proof_term=IDENTITY_PROOF)
        self.assertEqual(result["status"], "rejected", result)
        attempts = list(search(IDENTITY))
        self.assertEqual(attempts[-1]["status"], "kernel_checked", attempts)
        self.assertEqual(check(graph({"op": "nat", "value": 3}),
                               strategy="reflexivity")["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
