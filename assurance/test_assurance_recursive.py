"""Independent finite Boolean-closure oracle for the exact #531 research stack.

Claim is a deliberately small independent input fixture (not a repository copy).
No kernel proof or theorem admission is inferred from these tests.
"""
from dataclasses import dataclass
from itertools import combinations, product
import random
import unittest

from mathos.proof_analysis.recursive_gaps import analyze_recursive
from mathos.proof_analysis.completion_algebra import residual_completions
from mathos.proof_analysis.tga_engine import Limits, ResourceLimitError, minimal_blockers


@dataclass(frozen=True)
class Claim:
    state: str
    routes: tuple = ()


def powerset(xs):
    xs = sorted(xs)
    return [frozenset(s) for k in range(len(xs)+1) for s in combinations(xs,k)]


def minimal(family):
    return sorted([sorted(s) for s in set(family) if not any(t < s for t in family)],
                  key=lambda s: (len(s), s))


def closure(g, chosen):
    # Cumulative Boolean forward chaining, independent of antichain operations.
    known = set(chosen) | {k for k,c in g.items() if c.state == 'established_external'}
    stages = [known]
    while True:
        next_known = known | {k for k,c in g.items() if c.state == 'derived'
                              and any(all(p in known for p in r) for r in c.routes)}
        if next_known == known:
            return known, stages
        known = next_known
        stages.append(known)


def reachable(g, target):
    seen = {target}
    while True:
        new = seen | {p for k in seen for r in g[k].routes for p in r}
        if new == seen:
            return seen
        seen = new


def hitting(family, leaves):
    return minimal([s for s in powerset(leaves) if all(s & set(r) for r in family)])


class RecursiveAssurance(unittest.TestCase):
    def test_seeded_graphs_all_assignments(self):
        rng = random.Random(531)
        evaluations = residuals = blockers = 0
        leaves = ['a','b','c']
        assignments = powerset(leaves)
        for _ in range(1200):
            derived = ['x'+str(i) for i in range(rng.randrange(1,6))]
            keys = leaves + ['e'] + derived
            g = {k: Claim('open') for k in leaves}
            g['e'] = Claim('established_external')
            for k in derived:
                g[k] = Claim('derived', tuple(tuple(rng.choices(keys,k=rng.randrange(1,5)))
                                              for _ in range(rng.randrange(1,5))))
            ground = {s: closure(g,s) for s in assignments}
            for target in keys:
                report = analyze_recursive(g,target)
                family = minimal([s for s,(known,_) in ground.items() if target in known])
                self.assertEqual(report['minimal_completion_sets'],family)
                reach = reachable(g,target)
                D = sum(g[k].state == 'derived' for k in reach)
                self.assertEqual(report['productive_round_bound'],D)
                self.assertLessEqual(report['rounds'], D+1)
                # Global family equality occurs when all assignments have
                # stopped changing on the reachable subgraph.
                expected_rounds = 1 + max(max(i for i,stage in enumerate(stages)
                                             if i == 0 or (stage & reach) != (stages[i-1] & reach))
                                          for _,stages in ground.values())
                self.assertEqual(report['rounds'],expected_rounds)
                self.assertEqual(report['mathematical_certification'],'NOT_CERTIFIED')
                self.assertEqual(minimal_blockers(family),hitting(family,leaves))
                blockers += 1
                for s in assignments:
                    # No fresh antichain calculation used for the oracle.
                    expected = minimal([t for t in assignments if target in ground[t | s][0]])
                    self.assertEqual(residual_completions(family,sorted(s)),expected)
                    residuals += 1
                    evaluations += 1
        print(f'GRAPHS=1200 target_assignments={evaluations} residuals={residuals} blocker_families={blockers}')

    def test_exhaustive_families_and_cost_drop(self):
        leaves = ['a','b','c']
        sets = powerset(leaves)
        count = comparisons = 0
        for mask in range(1 << len(sets)):
            raw = [s for i,s in enumerate(sets) if (mask >> i) & 1]
            family = minimal(raw)
            self.assertEqual(minimal_blockers(family),hitting(family,leaves))
            # Hitting the minimal blockers recovers the original antichain.
            self.assertEqual(minimal_blockers(minimal_blockers(family)),family)
            for r in sets:
                actual = residual_completions([sorted(s) for s in raw],sorted(r))
                expected = minimal([s for s in sets if any(p <= s | r for p in raw)])
                self.assertEqual(actual,expected)
                comparisons += 1
                if family and family != [[]] and len(r) == 1:
                    m = min(map(len,family))
                    self.assertEqual(min(map(len,actual)) == m-1,
                                     any(len(p)==m and r <= set(p) for p in family))
            count += 1
        print(f'FAMILIES={count} residual_comparisons={comparisons}')

    def test_tight_bound_and_fail_closed(self):
        g = {'s':Claim('open')}
        for i in range(80):
            g[str(i)] = Claim('derived',(('s' if i==0 else str(i-1),),))
        r = analyze_recursive(g,'79')
        self.assertEqual(r['rounds'],81)
        self.assertEqual(r['minimal_completion_sets'],[['s']])
        for limits in (Limits(max_work=1), Limits(max_nodes=1), Limits(max_edges=1),
                       Limits(max_retained_sets=1)):
            with self.assertRaises(ResourceLimitError):
                analyze_recursive(g,'79',limits=limits)
        alternatives = {'a':Claim('open'),'b':Claim('open'),
                        'x':Claim('derived',(('a',),('b',)))}
        with self.assertRaises(ResourceLimitError):
            analyze_recursive(alternatives,'x',limits=Limits(max_frontier=1))
        with self.assertRaises(ValueError):
            residual_completions([['a']],[True])
        with self.assertRaises(ValueError):
            analyze_recursive({'a':Claim('open'),'x':Claim('derived',(('missing',),))},'a')


if __name__ == '__main__':
    unittest.main()
