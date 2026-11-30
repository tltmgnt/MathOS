"""Current-main finite antichain oracle and known boundary diagnostics.

Run against the pinned current Python files; no kernel or proof admission.
The boundary test intentionally reproduces outstanding weaknesses.
"""
from dataclasses import dataclass
import itertools as it
import unittest
from mathos.proof_analysis.recursive_gaps import analyze_recursive
from mathos.proof_analysis.tga_engine import Budget, Limits, ResourceLimitError, minimal_blockers

SETS = tuple(frozenset(i for i in range(4) if mask >> i & 1) for mask in range(16))


def families():
    for mask in range(1 << len(SETS)):
        f = {s for i, s in enumerate(SETS) if mask >> i & 1}
        if all(not (a < b) for a in f for b in f):
            yield f


def covers(f, a):
    return any(s <= a for s in f)


@dataclass(frozen=True)
class ClaimFixture:
    state: str
    routes: tuple = ()


class CurrentRecursive(unittest.TestCase):
    def test_insert_coverage_and_atomic_limits(self):
        antichains = pairs = checks = work_errors = frontier_errors = 0
        for f in families():
            antichains += 1
            for x in SETS:
                pairs += 1
                want = {s for s in SETS if covers(f | {x}, s)}
                expected = {s for s in want if not any(t < s for t in want)}
                actual = set(f)
                b = Budget(Limits())
                b.insert(actual, x)
                self.assertEqual(actual, expected)
                for assignment in SETS:
                    self.assertEqual(covers(actual, assignment), assignment in want)
                    checks += 1
                # Every reachable positive work limit strictly below success cost.
                for limit in range(1, b.work):
                    target = set(f)
                    limited = Budget(Limits(max_work=limit))
                    limited.peak_frontier = 7
                    with self.assertRaises(ResourceLimitError):
                        limited.insert(target, x)
                    self.assertEqual(target, f)
                    self.assertEqual(limited.peak_frontier, 7)
                    work_errors += 1
                # One below the size required on a genuinely growing insertion.
                if len(expected) > max(1, len(f)):
                    target = set(f)
                    limited = Budget(Limits(max_frontier=len(expected)-1))
                    limited.peak_frontier = 7
                    with self.assertRaises(ResourceLimitError):
                        limited.insert(target, x)
                    self.assertEqual(target, f)
                    self.assertEqual(limited.peak_frontier, 7)
                    frontier_errors += 1
        self.assertEqual((antichains, pairs, checks), (168, 2688, 43008))
        self.assertGreater(work_errors, 0)
        self.assertGreater(frontier_errors, 0)
        print('INSERT', antichains, pairs, checks, 'ATOMIC_WORK', work_errors, 'ATOMIC_FRONTIER', frontier_errors)

    def test_known_boundary_findings_still_reproduce(self):
        def graph(routes):
            return {'a': ClaimFixture('open'), 'b': ClaimFixture('open'),
                    'x': ClaimFixture('derived', routes)}
        good = analyze_recursive(graph((('a',),)), 'x')
        bad = analyze_recursive(graph((iter(['a']),)), 'x')
        self.assertEqual(good['minimal_completion_sets'], [['a']])
        self.assertEqual(bad['minimal_completion_sets'], [[]])
        self.assertEqual(bad['mathematical_certification'], 'NOT_CERTIFIED')
        self.assertEqual(analyze_recursive(graph(('ab',)), 'x')['minimal_completion_sets'], [['a', 'b']])
        self.assertEqual(minimal_blockers([['a', 'b']], limits=Limits(max_retained_sets=1)), [['a'], ['b']])
        print('KNOWN FINDINGS REPRODUCED: FV-20 consumed iterator; FV-21 retained-set limit')


if __name__ == '__main__':
    unittest.main()
