"""Dispatch orchestration controls. No GitHub calls or workflow dispatches."""
import itertools
import unittest
from unittest.mock import patch
from mathos.research import dispatch_release_checks as d

SHA = 'a' * 40
WORKFLOWS = d.REQUIRED_WORKFLOWS

def evidence(states):
    return {'on_main': True, 'workflows': [{'workflow': w, 'status': s} for w, s in zip(WORKFLOWS, states)]}

class DispatchAssurance(unittest.TestCase):
    def test_all_status_patterns(self):
        n = calls = 0
        for states in itertools.product(('passed', 'not_passed', 'missing_exact_release_run'), repeat=len(WORKFLOWS)):
            with patch.object(d, 'audit', return_value=evidence(states)), patch.object(d.subprocess, 'check_output', return_value=SHA+'\n') as head, patch.object(d.subprocess, 'run') as run:
                d.dispatch(SHA)
                want = [w for w,s in zip(WORKFLOWS, states) if s == 'missing_exact_release_run']
                self.assertEqual([c.args[0][3] for c in run.call_args_list], want)
                self.assertEqual(head.call_count,len(want))
                calls += len(want)
                n += 1
        print('PATTERNS',n,'SIMULATED_DISPATCHES',calls)

    def test_inventory_and_partial_progress(self):
        good = evidence(['missing_exact_release_run']*len(WORKFLOWS))
        for bad in ({**good,'on_main':False}, {**good,'error':'unavailable'}, {**good,'workflows':good['workflows'][:-1]}):
            with patch.object(d,'audit',return_value=bad), patch.object(d.subprocess,'run') as run, patch.object(d.subprocess,'check_output') as head:
                with self.assertRaises(RuntimeError): d.dispatch(SHA)
                run.assert_not_called(); head.assert_not_called()
        with patch.object(d,'audit',return_value=good), patch.object(d.subprocess,'check_output',side_effect=[SHA,'b'*40]), patch.object(d.subprocess,'run') as run:
            with self.assertRaises(RuntimeError): d.dispatch(SHA)
            self.assertEqual(run.call_count,1)
        print('INCOMPLETE INVENTORY REJECTED; MAIN MOVE BETWEEN DISPATCHES STOPS LATER CALLS')

    def test_ref_race_scope(self):
        # Model a main update between successful preflight and branch-name dispatch.
        # This is a substituted service model, not an observed GitHub race.
        moving = {'head': SHA}
        seen = []
        def read(*args,**kwargs):
            old = moving['head']; moving['head'] = 'b'*40; return old
        def dispatch(cmd,**kwargs):
            self.assertEqual(cmd[-2:], ['--ref','main'])
            seen.append(moving['head'])
        good=evidence(['missing_exact_release_run']+['passed']*(len(WORKFLOWS)-1))
        with patch.object(d,'audit',return_value=good), patch.object(d.subprocess,'check_output',side_effect=read), patch.object(d.subprocess,'run',side_effect=dispatch):
            d.dispatch(SHA)
        self.assertEqual(seen,['b'*40])
        print('MODELED REF RACE: DISPATCH MAY TARGET NEW HEAD; EXACT SHA AUDITOR REMAINS REQUIRED')

if __name__=='__main__': unittest.main()
