"""Finite exhaustive checks of the actual Budget.insert implementation."""
from itertools import combinations, permutations
import unittest

from remetheon.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError


UNIVERSE = ("a", "b", "c", "d")
SUBSETS = tuple(frozenset(s) for n in range(5) for s in combinations(UNIVERSE, n))


def antichains(start=0, chosen=()):
    yield frozenset(chosen)
    for index in range(start, len(SUBSETS)):
        candidate = SUBSETS[index]
        if all(not (candidate <= old or old <= candidate) for old in chosen):
            yield from antichains(index + 1, (*chosen, candidate))


def minimum(family):
    return {p for p in family if not any(q < p for q in family)}


def covers(family, assignment):
    return any(p <= assignment for p in family)


class AntichainInsertionTests(unittest.TestCase):
    def test_exhaustive_four_leaf_insertion_and_coverage(self):
        families = pairs = coverage_checks = 0
        for family in antichains():
            families += 1
            for candidate in SUBSETS:
                pairs += 1
                frontier = set(family)
                budget = Budget(Limits())
                budget.insert(frontier, candidate)
                union = set(family) | {candidate}
                self.assertEqual(frontier, minimum(union))
                self.assertEqual(frontier, minimum(frontier))
                self.assertLessEqual(frontier, union)
                for assignment in SUBSETS:
                    coverage_checks += 1
                    self.assertEqual(covers(frontier, assignment), covers(union, assignment))
        self.assertEqual((families, pairs, coverage_checks), (168, 2688, 43008))

    def test_every_reachable_work_exhaustion_boundary(self):
        for family in antichains():
            for candidate in SUBSETS:
                trial = set(family)
                success = Budget(Limits())
                success.insert(trial, candidate)
                for cutoff in range(1, success.work):
                    frontier = set(family)
                    budget = Budget(Limits(max_work=cutoff))
                    budget.peak_frontier = len(frontier)
                    with self.assertRaises(ResourceLimitError):
                        budget.insert(frontier, candidate)
                    self.assertEqual(frontier, set(family))
                    self.assertEqual(budget.peak_frontier, len(family))
                    self.assertEqual(budget.work, cutoff + 1)

    def test_frontier_limit_and_dominated_noop(self):
        a, b = frozenset({"a"}), frozenset({"b"})
        frontier = {a}
        budget = Budget(Limits(max_frontier=1))
        budget.peak_frontier = 1
        with self.assertRaises(ResourceLimitError):
            budget.insert(frontier, b)
        self.assertEqual(frontier, {a})
        self.assertEqual(budget.peak_frontier, 1)
        self.assertGreater(budget.work, 0)
        budget.insert(frontier, a | b)
        budget.insert(frontier, a)
        self.assertEqual(frontier, {a})
        budget.insert(frontier, frozenset())
        self.assertEqual(frontier, {frozenset()})

    def test_fold_order_independence(self):
        family = [frozenset(s) for s in ("ab", "bc", "a", "cd", "bcd")]
        for order in permutations(family):
            frontier = set()
            budget = Budget(Limits())
            for candidate in order:
                budget.insert(frontier, candidate)
            self.assertEqual(frontier, minimum(family))


if __name__ == "__main__":
    unittest.main()
