"""Finite feasibility and minimizer orchestration controls, not kernel replay.

The exact optimizer executes; proof extraction and synthesis are replaced by
explicit mathematical test oracles. No theorem-memory admission is performed.
"""
import itertools as it
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from mathos.memory import contextual_minimization as m

IDS = tuple(f'{i+1:064x}' for i in range(4))
ROOT = 'f'*64
SETS = tuple(frozenset(x for i,x in enumerate(IDS) if mask >> i & 1) for mask in range(16))


def context():
    c = object.__new__(m.ContextualDiscovery)
    c.memory = SimpleNamespace(db=SimpleNamespace(in_transaction=False))
    c.goal_id, c.target_id, c._hypotheses = 'conditional', 'target', ['local']
    return c


def run_model(order, feasible, *, decide=None, fail_final=False, mismatch=False, **kw):
    records = {ROOT: list(order)}
    calls = []
    def selected(ctx, proof):
        calls.append(proof)
        if fail_final and len(calls) > 1 and proof == ROOT:
            raise ValueError('incumbent revoked in fixture')
        return list(records[proof])
    def propose(ctx, reduced, **kwargs):
        status = decide(reduced) if decide else ('kernel_checked' if feasible(frozenset(reduced)) else 'unresolved')
        if status != 'kernel_checked':
            return {'status': status}
        assert feasible(frozenset(reduced)), 'oracle cannot assert false feasibility'
        rid = f'{100+len(records):064x}'
        records[rid] = list(order if mismatch else reduced)
        return {'status': 'kernel_checked', 'proof': rid}
    with patch.object(m, '_selected', side_effect=selected), patch.object(m, 'prove_with_records', side_effect=propose):
        result = m.minimize_records(context(), ROOT, **kw)
    assert records[ROOT] == list(order)
    return result, calls


class ContextualAssurance(unittest.TestCase):
    def test_exact_monotone_oracle(self):
        families = cases = 0
        for mask in range(1 << len(SETS)):
            minima = [s for i,s in enumerate(SETS) if mask >> i & 1]
            if not minima or any(a < b for a in minima for b in minima):
                continue
            families += 1
            feasible = lambda s: any(x <= s for x in minima)
            for order in it.permutations(IDS):
                r, calls = run_model(order, feasible)
                final = frozenset(r['selected_records'])
                self.assertEqual(r['status'], 'kernel_checked')
                self.assertEqual(r['minimality_certification'], 'NOT_CERTIFIED')
                self.assertEqual(r['optimization_status'], 'deletion_pass_complete')
                self.assertIn(final, minima)
                self.assertEqual(len(r['trials']), 4)
                self.assertEqual(calls[0], ROOT)
                self.assertEqual(calls[-1], r['proof'])
                cases += 1
        self.assertEqual((families,cases), (167,4008))
        print('MONOTONE_MODELS',families,'ORDERED_DELETION_PASSES',cases)

    def test_inclusion_not_cardinality(self):
        a,b,c,_ = IDS
        feasible = lambda s: a in s or {b,c} <= s
        r,_ = run_model((a,b,c), feasible)
        self.assertEqual(r['selected_records'], [b,c])
        self.assertTrue(feasible({a}))
        r,_ = run_model((b,c,a), feasible)
        self.assertEqual(r['selected_records'], [a])
        print('ORDER_DEPENDENCE',2,1)

    def test_incomplete_search_is_not_negative_evidence(self):
        a,b,*_ = IDS
        feasible = lambda s: a in s
        r,_ = run_model((a,b), feasible, decide=lambda _: 'unresolved')
        self.assertEqual(r['selected_records'], [a,b])
        self.assertEqual(r['optimization_status'],'deletion_pass_complete')
        self.assertEqual(r['minimality_certification'],'NOT_CERTIFIED')
        self.assertTrue(feasible({a}))
        print('INCOMPLETE_SEARCH_RETAINS_REDUNDANCY')

    def test_limits_and_replay_fail_closed(self):
        a,b,*_ = IDS
        feasible = lambda s: a in s
        for kw, outcome in [({'max_trials':0},'trial_limit'),
                            ({'decide':lambda _: 'deferred'},'deferred'),
                            ({'limits':m.Limits(max_work=1)},'deferred')]:
            r,_ = run_model((a,b), feasible, **kw)
            self.assertEqual(r['proof'],ROOT)
            self.assertEqual(r['optimization_status'],outcome)
        r,_ = run_model((a,b), feasible, mismatch=True)
        self.assertEqual(r['proof'],ROOT)
        self.assertEqual(r['trials'][-1]['status'],'candidate_replay_failed')
        r,_ = run_model((a,b), feasible, max_trials=0, fail_final=True)
        self.assertEqual(r['status'],'deferred')
        self.assertEqual(r['optimization_status'],'incumbent_unusable')
        self.assertNotIn('proof',r)
        print('LIMIT_AND_REPLAY_CONTROLS',5)


if __name__ == '__main__': unittest.main()
