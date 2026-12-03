import itertools
import unittest

from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError, analyze_exact


def oracle(graph, target):
    leaves = sorted(k for k, c in graph.items() if c.state == "open")
    minimal = []
    for n in range(len(leaves) + 1):
        for values in itertools.combinations(leaves, n):
            chosen = set(values)
            known = chosen | {k for k, c in graph.items() if c.state == "established_external"}
            while True:
                updated = known | {k for k, c in graph.items() if c.state == "derived"
                                   and any(set(r) <= known for r in c.routes)}
                if updated == known:
                    break
                known = updated
            if target in known and not any(old <= chosen for old in minimal):
                minimal.append(chosen)
    return [sorted(s) for s in minimal]


def derived(*routes):
    return Claim("derived", "derived", routes)


class RecursiveGapTests(unittest.TestCase):
    def test_exhaustive_small_recursive_models(self):
        keys = ("a", "b", "x", "y")
        routes = [(k,) for k in keys] + list(itertools.combinations(keys, 2))
        options = [(r,) for r in routes] + list(itertools.combinations(routes, 2))
        for left, right in itertools.product(options, repeat=2):
            graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                     "x": derived(*left), "y": derived(*right)}
            result = analyze_recursive(graph, "x")
            self.assertEqual(result["minimal_completion_sets"], oracle(graph, "x"))
            self.assertLessEqual(result["rounds"], result["stabilization_round_bound"])
            self.assertLessEqual(result["productive_round_bound"], 2)

    def test_cycles_and_external_grounding(self):
        graph = {"x": derived(("y",)), "y": derived(("x",))}
        self.assertEqual(analyze_recursive(graph, "x")["status"], "NO_GROUNDED_ROUTE")
        graph["e"] = Claim("external", "established_external")
        graph["y"] = derived(("x",), ("e",))
        self.assertEqual(analyze_recursive(graph, "x")["minimal_completion_sets"], [[]])
        graph["a"] = Claim("a", "open")
        graph["y"] = derived(("x",), ("a",))
        self.assertEqual(analyze_recursive(graph, "x")["minimal_completion_sets"], [["a"]])

    def test_tight_chain_bound_and_disconnected_vertices(self):
        graph = {"a": Claim("a", "open")}
        self.assertEqual(analyze_recursive(graph, "a")["rounds"], 1)
        previous = "a"
        for n in range(128):
            key = "d" + str(n)
            graph[key] = derived((previous,))
            previous = key
        graph["disconnected"] = derived(("disconnected",))
        result = analyze_recursive(graph, previous)
        self.assertEqual(result["minimal_completion_sets"], [["a"]])
        self.assertEqual(result["productive_round_bound"], 128)
        self.assertEqual(result["stabilization_round_bound"], 129)
        self.assertEqual(result["rounds"], 129)

    def test_alternatives_stabilize_uniformly_across_assignments(self):
        # Each assignment can activate a different path, but the same D
        # bound applies simultaneously to their symbolic representation.
        graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                 "x": derived(("a",), ("y",)),
                 "y": derived(("b",), ("x",))}
        result = analyze_recursive(graph, "x")
        self.assertEqual(result["minimal_completion_sets"], [["a"], ["b"]])
        self.assertEqual(result["rounds"], 3)
        self.assertEqual(result["stabilization_round_bound"], 3)

    def test_dag_compatibility_and_budget(self):
        graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                 "x": derived(("a", "b"), ("a",))}
        self.assertEqual(analyze_recursive(graph, "x")["minimal_completion_sets"],
                         analyze_exact(graph, "x")["minimal_completion_sets"])
        with self.assertRaises(ResourceLimitError):
            analyze_recursive(graph, "x", limits=Limits(max_work=1))
        graph["bad"] = derived(("missing",))
        with self.assertRaises(ValueError):
            analyze_recursive(graph, "x")


if __name__ == "__main__":
    unittest.main()
