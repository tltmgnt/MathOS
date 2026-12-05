import itertools
import unittest

from remetheon.proof_analysis.completion_algebra import residual_completions
from remetheon.proof_analysis.gap_analysis import Claim
from remetheon.proof_analysis.recursive_gaps import analyze_recursive
from remetheon.proof_analysis.tga_engine import Limits, ResourceLimitError


class CompletionAlgebraTests(unittest.TestCase):
    def test_exhaustive_residuals_against_fresh_graph_analysis(self):
        keys = ("a", "b", "x", "y")
        routes = [(k,) for k in keys] + list(itertools.combinations(keys, 2))
        options = [(r,) for r in routes] + list(itertools.combinations(routes, 2))
        for left, right in itertools.product(options, repeat=2):
            graph = {"a": Claim("a", "open"), "b": Claim("b", "open"),
                     "x": Claim("x", "derived", left), "y": Claim("y", "derived", right)}
            family = analyze_recursive(graph, "x")["minimal_completion_sets"]
            for resolved in ([], ["a"], ["b"], ["a", "b"]):
                updated = dict(graph)
                for k in resolved:
                    updated[k] = Claim(k, "established_external")
                actual = residual_completions(family, resolved)
                self.assertEqual(actual, analyze_recursive(updated, "x")["minimal_completion_sets"])
                if family and family != [[]] and len(resolved) == 1:
                    m = min(map(len, family))
                    incidence = any(len(s) == m and resolved[0] in s for s in family)
                    self.assertEqual(min(map(len, actual)), m - int(incidence))

    def test_pruning_and_empty_family_boundaries(self):
        self.assertEqual(residual_completions([], ["a"]), [])
        self.assertEqual(residual_completions([[]], ["a"]), [[]])
        self.assertEqual(residual_completions([["a"], ["b", "c"]], ["a"]), [[]])
        self.assertEqual(residual_completions([["a", "b"], ["b", "c"]], ["a", "c"]), [["b"]])
        self.assertEqual(residual_completions([["a", "b"], ["b", "c"]], ["unrelated"]),
                         [["a", "b"], ["b", "c"]])

    def test_invalid_input_and_budget_fail_closed(self):
        for family, resolved in [([[] , [None]], []), ([["a"]], "a"), (["a"], []), ([], [""])]:
            with self.assertRaises(ValueError):
                residual_completions(family, resolved)
        with self.assertRaises(ResourceLimitError):
            residual_completions([["a"], ["b"]], [], limits=Limits(max_frontier=1))
        with self.assertRaises(ResourceLimitError):
            residual_completions([["a"]], [], limits=Limits(max_work=1))


if __name__ == "__main__":
    unittest.main()
