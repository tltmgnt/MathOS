import copy
import itertools
import unittest

from mathos.research.topology_foundations import (
    FiniteTopology, finite_metric, map_certificate, verify_map,
)
from mathos.research.topological_gaps import TRACKS, infrastructure_report


def subsets(n):
    return [set(i for i in range(n) if mask & (1 << i))
            for mask in range(1 << n)]


def spaces(n):
    edges = [(i, j) for i in range(n) for j in range(n) if i != j]
    for mask in range(1 << len(edges)):
        rows = [{i} for i in range(n)]
        for k, (i, j) in enumerate(edges):
            if mask & (1 << k):
                rows[i].add(j)
        try:
            yield FiniteTopology.from_rows([sorted(r) for r in rows])
        except ValueError:
            pass


class FiniteTopologyTests(unittest.TestCase):
    def test_exhaustive_small_open_set_oracle(self):
        for t in spaces(3):
            all_sets = subsets(3)
            opens = [s for s in all_sets if t.is_open(s)]
            for a in opens:
                for b in opens:
                    self.assertIn(a | b, opens)
                    self.assertIn(a & b, opens)
            for s in all_sets:
                interior = set().union(*(a for a in opens if a <= s))
                closed_supersets = [set(range(3)) - a for a in opens
                                    if s <= set(range(3)) - a]
                closure = set.intersection(*closed_supersets)
                self.assertEqual(set(t.interior(s)), interior)
                self.assertEqual(set(t.closure(s)), closure)
            clopen = [s for s in opens if set(range(3)) - s in opens]
            for x in range(3):
                component = set.intersection(*(s for s in clopen if x in s))
                self.assertIn(sorted(component), t.components())

    def test_all_maps_small_spaces(self):
        for source in spaces(3):
            for target in spaces(2):
                for f in itertools.product(range(2), repeat=3):
                    images = list(f)
                    expected = all(source.is_open([x for x in range(3) if f[x] in u])
                                   for u in subsets(2) if target.is_open(u))
                    c = map_certificate(source, target, images)
                    self.assertEqual(c["continuous"], expected)
                    self.assertTrue(verify_map(source, target, images, c))
                    forged = dict(c, continuous=not expected)
                    self.assertFalse(verify_map(source, target, images, forged))

    def test_nonhausdorff_and_periodic_limits(self):
        s = FiniteTopology.from_rows([[0, 1], [1]])
        self.assertEqual(s.separation(), {"T0": True, "T1": False, "Hausdorff": False})
        self.assertEqual(s.components(), [[0, 1]])
        self.assertEqual(s.periodic_limits([1]), [0, 1])
        self.assertEqual(s.periodic_limits([0, 1]), [0])
        self.assertEqual(s.subcover([[1], [0, 1]]), [0, 1])
        with self.assertRaises(ValueError):
            s.subcover([[1]])
        with self.assertRaises(ValueError):
            s.subcover([[0], [1]])

    def test_homeomorphism_and_invalid_data(self):
        s = FiniteTopology.from_rows([[0, 1], [1]])
        reverse = FiniteTopology.from_rows([[0], [0, 1]])
        c = map_certificate(s, reverse, [1, 0])
        self.assertTrue(c["homeomorphism"])
        self.assertTrue(verify_map(s, reverse, [1, 0], c))
        self.assertFalse(verify_map(s, reverse, [1, 0], dict(c, homeomorphism=False)))
        discrete = FiniteTopology.from_rows([[0], [1]])
        c = map_certificate(discrete, s, [0, 1])
        self.assertTrue(c["continuous"])
        self.assertFalse(c["homeomorphism"])
        self.assertTrue(verify_map(discrete, s, [0, 1], c))
        for rows in ([[1], [1]], [[0, 1], [1, 2], [2]], [[False]], [[0, 0]]):
            with self.assertRaises(ValueError):
                FiniteTopology.from_rows(rows)
        self.assertFalse(verify_map(s, reverse, [True, 0], {}))
        self.assertFalse(verify_map(s, reverse, [0, 1], {
            "schema": "mathos.finite-topology.map/1", "continuous": False,
            "homeomorphism": False, "witness": [1, 0],
        }))

    def test_metric_and_empty_space(self):
        t = finite_metric([[0, "1/2", 1], ["1/2", 0, "1/2"], [1, "1/2", 0]])
        self.assertTrue(t.separation()["Hausdorff"])
        self.assertEqual(t.components(), [[0], [1], [2]])
        self.assertEqual(t.periodic_limits([0, 1]), [])
        for bad in ([[0, 0], [0, 0]], [[0, 2], [1, 0]],
                    [[0, 1, 3], [1, 0, 1], [3, 1, 0]], [[0, 0.5], [0.5, 0]]):
            with self.assertRaises(ValueError):
                finite_metric(bad)
        empty = FiniteTopology.from_rows([])
        self.assertEqual(empty.components(), [])
        self.assertEqual(empty.subcover([]), [])
        self.assertTrue(map_certificate(empty, empty, [])["homeomorphism"])

    def test_no_fixed_point_ceiling(self):
        t = FiniteTopology.from_rows([[i] for i in range(300)])
        f = list(reversed(range(300)))
        self.assertTrue(verify_map(t, t, f, map_certificate(t, t, f)))


class InfrastructureTests(unittest.TestCase):
    def test_all_tracks_and_no_promotion(self):
        from mathos.research.tga_all_problems import TRACKS as canonical_tracks
        result = infrastructure_report()
        self.assertEqual(set(result["tracks"]), set(canonical_tracks))
        self.assertEqual(set(result["boundaries"]), set(TRACKS))
        self.assertEqual(result["canonical_claim_promotions"], 0)
        self.assertEqual(result["mathematical_certification"], "NOT_CERTIFIED")
        for key, packet in result["tracks"].items():
            self.assertEqual(packet["status"], "BLOCKED")
            self.assertEqual(packet["minimal_completion_sets"], [sorted(TRACKS[key])])
            self.assertEqual(packet["finite_oracle"]["status"], "PASS")
        self.assertNotIn("invariant_bounds", result["joint"]["minimal_completion_sets"][0])
        self.assertIn("invariant_bounds", result["optional_pnp_topology"]["minimal_completion_sets"][0])

    def test_canonical_overlay_does_not_promote(self):
        from mathos.research import tga_all_problems
        result = tga_all_problems.topology()
        self.assertEqual(result["registered_project_joint"]["status"], "BLOCKED")
        self.assertEqual(result["registered_external_poincare_joint"]["status"], "BLOCKED")
        self.assertEqual(result["topology_infrastructure"]["canonical_claim_promotions"], 0)


if __name__ == "__main__":
    unittest.main()
