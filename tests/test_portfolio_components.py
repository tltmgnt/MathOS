import itertools
import unittest

from mathos.memory.portfolio_components import component_optimum
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError


def oracle(model, k):
    return max(sum(row["weight"] for row in model["scenarios"]
                   if set(row["live"]).intersection(subset))
               for count in range(min(k, len(model["routes"])) + 1)
               for subset in itertools.combinations(model["routes"], count))


class ComponentTests(unittest.TestCase):
    def test_all_three_route_incidence_families(self):
        routes = [0, 1, 2]
        masks = [list(s) for n in range(1, 4)
                 for s in itertools.combinations(routes, n)]
        for mask in range(1 << len(masks)):
            rows = [{"weight": i + 1, "live": live}
                    for i, live in enumerate(masks) if mask & (1 << i)]
            model = {"routes": routes, "scenarios": rows}
            for k in range(4):
                r = component_optimum(model, k)
                self.assertEqual(r["score"], oracle(model, k))
                self.assertLessEqual(sum(r["allocation"]), k)
                self.assertLessEqual(len(r["selected"]), k)

    def test_separability_and_zero_weight_bridge(self):
        model = {"routes": [0, 1, 2, 3], "scenarios": [
            {"weight": 5, "live": [0, 1]}, {"weight": 4, "live": [2, 3]},
            {"weight": 0, "live": [0, 2]}, {"weight": 100, "live": []}]}
        r = component_optimum(model, 2)
        self.assertEqual(r["components"], [[0, 1], [2, 3]])
        self.assertEqual(r["score"], 9)
        self.assertEqual(r["local_value_tables"], [[0, 5, 5], [0, 4, 4]])
        for invalid in ([[0], [1, 2, 3]], [[0, 1], [1, 2, 3]], [[0, 1]]):
            with self.assertRaises(ValueError):
                component_optimum(model, 2, components=invalid)
        model["scenarios"][2]["weight"] = 1
        self.assertEqual(component_optimum(model, 2)["components"], [[0, 1, 2, 3]])

    def test_disconnected_capacity_tables_and_limits(self):
        model = {"routes": list(range(12)), "scenarios": [
            {"weight": i + 1, "live": [2*i, 2*i+1]} for i in range(6)]}
        r = component_optimum(model, 3)
        self.assertEqual(r["score"], 15)
        self.assertEqual(len(r["components"]), 6)
        self.assertEqual(r["local_subsets_evaluated"], 24)
        self.assertEqual(r["score"], oracle(model, 3))
        self.assertEqual(component_optimum({"routes": [], "scenarios": []}, 9)["score"], 0)
        with self.assertRaises(ResourceLimitError):
            component_optimum(model, 3, limits=Limits(max_work=1))
        with self.assertRaises(ResourceLimitError):
            component_optimum(model, 3, limits=Limits(max_retained_sets=2))
