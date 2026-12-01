"""Exact function extracts, synthetic resource and report oracles; no kernel."""
from collections import Counter
import copy
import hashlib
import itertools as it
import json
from pathlib import Path
from time import perf_counter
import unittest

ARMS = ('full_pool', 'guided', 'full_then_minimize')
CALIBRATION = ('local_only', 'redundant_chain')
EVALUATION = ('alternative_chains', 'unresolved', 'boolean_bridge', 'logical_projection')
class ResourceLimitError(Exception): pass

def obligation(graph): return {'fixture': graph}
def _digest(x): return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
extract = Path(__file__).with_name('strategy_function_extract.py')
if not extract.exists(): extract = Path(__file__).with_name('evidence') / extract.name
exec(compile(extract.read_text(), str(extract), 'exec'))


def report(name, bits=(True, False, True)):
    return dict(case=name, profile='fixture', check_cap=8, work_cap=16,
                phase_limits={'max_work': 16}, max_replays=4, per_check_timeout=1,
                baseline='synthetic-baseline', goal='synthetic-goal', runs=[
                    dict(arm=a, baseline='synthetic-baseline', goal='synthetic-goal',
                         verified_success=ok, checker_calls=i+1, charged_work_units=i+2,
                         direct_selected_records=i if ok else None,
                         final_replay='kernel_checked' if ok else 'not_attempted',
                         proof='synthetic-not-a-proof' if ok else None)
                    for i,(a,ok) in enumerate(zip(ARMS,bits))])

class StrategyAssurance(unittest.TestCase):
    def test_work_trace(self):
        count=0
        for cap in range(1,8):
            for charges in it.product(range(4), repeat=5):
                delegated=[]; meter=Meter(None, lambda b,n: delegated.append(n), 1,cap)
                expected=0; denied=0; accepted=[]
                for n in charges:
                    if expected+n<=cap:
                        meter.tick(None,n); expected+=n; accepted.append(n)
                    else:
                        with self.assertRaises(ResourceLimitError): meter.tick(None,n)
                        denied+=1
                self.assertEqual((meter.work,meter.denied_work,delegated),(expected,denied,accepted))
                count+=1
        print('WORK_TRACES',count)

    def test_checker_and_local_limit_boundary(self):
        called=[]
        def checker(g,**kw):
            called.append(g)
            if g==1: raise RuntimeError('fixture failure')
            return {'status':'rejected'}
        def tick(b,n): raise ResourceLimitError('fixture local limit')
        m=Meter(checker,tick,2,4)
        self.assertEqual(m.check(0)['status'],'rejected')
        with self.assertRaises(RuntimeError): m.check(1)
        self.assertEqual(m.check(2)['status'],'deferred')
        self.assertEqual((called,m.checks,m.denied_checks,dict(m.outcomes)),([0,1],2,1,{'rejected':1}))
        with self.assertRaises(ResourceLimitError): m.tick(None,3)
        self.assertEqual(m.work,3) # shared charge precedes local tick
        with self.assertRaises(ResourceLimitError): m.tick(None,2)
        self.assertEqual((m.work,m.denied_work),(3,1))
        for amount in (-1,True,1.5):
            with self.assertRaises(ValueError): m.tick(None,amount)
        print('CHECKER_EXCEPTION_AND_LOCAL_REJECTION_CHARGED; denied work not delegated')

    def test_rank_and_summary(self):
        fields=('successes','successful_direct_records','checker_calls','work')
        vals=list(it.product(range(2),repeat=4)); count=0
        def better(x,y):
            for k in fields:
                if x[k]!=y[k]: return x[k]>y[k] if k=='successes' else x[k]<y[k]
            return False
        for a,b,c in it.product(vals,repeat=3):
            scores={arm:dict(zip(fields,v)) for arm,v in zip(ARMS,(a,b,c))}
            order=rank(scores)
            for i,x in enumerate(order):
                for y in order[i+1:]:
                    self.assertFalse(better(scores[y],scores[x]))
                    if scores[x]==scores[y]: self.assertLess(ARMS.index(x),ARMS.index(y))
            count+=1
        for bits in it.product((False,True),repeat=6):
            rows=[report('a',bits[:3]),report('b',bits[3:])]
            s=summarize(rows)
            for i,arm in enumerate(ARMS):
                n=int(bits[i])+int(bits[i+3])
                self.assertEqual(s[arm],dict(successes=n,checker_calls=2*(i+1),work=2*(i+2),successful_direct_records=i*n))
        print('RANK_CASES',count,'SUMMARY_PATTERNS',64)

    def test_report_scope(self):
        cal=[report(n) for n in CALIBRATION]; ev=[report(n) for n in EVALUATION]
        policy=calibrate(cal); original=evaluate(policy,ev)
        for change in ('missing','duplicate','budget','goal','success','checks','policy'):
            rows=copy.deepcopy(ev); p=copy.deepcopy(policy)
            if change=='missing': rows[0]['runs'].pop()
            if change=='duplicate': rows[0]['runs'][1]=copy.deepcopy(rows[0]['runs'][0])
            if change=='budget': rows[0]['check_cap']+=1
            if change=='goal': rows[0]['runs'][0]['goal']='other'
            if change=='success': rows[0]['runs'][0]['final_replay']='not_attempted'
            if change=='checks': rows[0]['runs'][0]['checker_calls']=9
            if change=='policy': p['chosen']='guided'
            with self.assertRaises(ValueError): evaluate(p,rows)
        # Not actual execution: all rows have identical fake goal/baseline and proof labels.
        self.assertEqual(original['chosen_scores']['successes'],4)
        altered=copy.deepcopy(ev)
        for r in altered:
            for a in r['runs']:
                a['elapsed_seconds']=-999
                if a['verified_success']: a['checker_calls']=0; a['proof']=''
        self.assertEqual(evaluate(policy,altered)['chosen_scores']['successes'],4)
        p=copy.deepcopy(policy); p['scores']['guided']['successes']=100
        p['chosen']='guided'; p['policy_id']=_digest({k:v for k,v in p.items() if k!='policy_id'})
        self.assertEqual(evaluate(p,ev)['chosen'],'guided')
        print('7 structural controls rejected; fake labels, zero checks, rehashed policy accepted (not proof validation)')

if __name__=='__main__': unittest.main()
