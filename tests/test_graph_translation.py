"""Metamorphic checks of concrete graph translation, not a Python proof."""
from itertools import product
import unittest

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive


def derived(*routes):
    return Claim("derived", "derived", routes)


def translated(graph, names, repeat=False):
    result = {}
    for key, claim in graph.items():
        routes = tuple(tuple(names[d] for d in route for _ in range(2 if repeat else 1))
                       for route in claim.routes)
        result[names[key]] = Claim(claim.label, claim.state, routes, claim.note)
    return result


class GraphTranslationTests(unittest.TestCase):
    def test_renaming_duplicate_premises_and_disconnected_components(self):
        choices = [
            (("x",),), (("y",),), (("a",),), (("b",),),
            (("a", "b"),), (("x", "y"),), (("a",), ("y",)), (("b",), ("x",)),
        ]
        names = {"a": "z", "b": "q", "x": "k", "y": "j"}
        checks = 0
        for left, right in product(choices, repeat=2):
            graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                     "x": derived(*left), "y": derived(*right)}
            renamed = translated(graph, names, repeat=True)
            expanded = dict(graph, disconnected=derived(("disconnected",)),
                            unused=Claim("unused", "established_external"))
            for target in ("x", "y"):
                original = analyze_recursive(graph, target)
                moved = analyze_recursive(renamed, names[target])
                disconnected = analyze_recursive(expanded, target)
                expected = {frozenset(names[k] for k in s)
                            for s in original["minimal_completion_sets"]}
                self.assertEqual({frozenset(s) for s in moved["minimal_completion_sets"]}, expected)
                for field in ("status", "rounds", "productive_round_bound", "stabilization_round_bound"):
                    self.assertEqual(original[field], moved[field])
                    self.assertEqual(original[field], disconnected[field])
                self.assertEqual(original["minimal_completion_sets"],
                                 disconnected["minimal_completion_sets"])
                checks += 1
        self.assertEqual(checks, 128)

    def test_invalid_disconnected_component_is_not_silently_discarded(self):
        graph = {"a": Claim("a", "open"), "bad": derived(("missing",))}
        with self.assertRaises(ValueError):
            analyze_recursive(graph, "a")


if __name__ == "__main__":
    unittest.main()
