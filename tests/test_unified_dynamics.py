import copy
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory, _digest
from mathos.research.operator_algebra import _encode
from mathos.research import polynomial_conservation as d
from mathos.research import continuous_invariants as c
from mathos.research import observable_closure as o
from mathos.research import differential_relations as r
from mathos.research import lyapunov_synthesis as l
from mathos.research import nonlinear_stability as s
from mathos.research.unified_dynamics import (
    UnifiedDynamics, envelope, job, observable_action, prove, verify,
)


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


X=poly(((1,),1))
X2=poly(((2,),1))
MAP=d.polynomial_map(1,[X])
ZERO=c.vector_field(1,[[]])
FIELD=c.vector_field(1,[poly(((1,),-1))])
BASE=l.certificate(FIELD,X2,[],[{"weight":"2","polynomial":X}])
REL=r.problem(FIELD,X)
JOBS=[
    job("discrete_invariant",MAP),
    job("continuous_invariant",ZERO),
    job("discrete_bridge",{"target":MAP,"source":MAP}),
    job("discrete_closure",o.problem(MAP,[X])),
    job("differential_relation",REL),
    job("lyapunov",l.problem(FIELD,max_weight=1)),
    job("strict_stability",s.problem(FIELD,BASE,["3","2","1"])),
]
CHECKED=["invariant_checked","invariant_checked","bridge_checked","closure_checked",
         "relation_checked","lyapunov_checked","strict_dissipation_checked"]


class UnifiedDynamicsTests(unittest.TestCase):
    def test_typed_action_and_binding(self):
        self.assertEqual(observable_action(MAP,X2),X2)
        self.assertEqual(observable_action(FIELD,X2),poly(((2,),-2)))
        with self.assertRaises(ValueError):
            job("continuous_invariant",MAP)
        with self.assertRaises(ValueError):
            job("discrete_invariant",FIELD)
        with self.assertRaises(ValueError):
            job("unknown",MAP)
        j=JOBS[0]
        item=envelope(j,d.candidate(MAP,X))
        self.assertEqual(verify(j,item,work_cap=10000)["status"],"invariant_checked")
        self.assertEqual(verify(j,item,work_cap=0)["status"],"deferred")
        self.assertEqual(verify(JOBS[1],item,work_cap=10000)["status"],"rejected")
        bad=copy.deepcopy(item)
        bad["kind"]="continuous_invariant"
        self.assertEqual(verify(j,bad,work_cap=10000)["status"],"rejected")
        # Rewrapping a discrete certificate cannot convert its native semantics.
        self.assertEqual(verify(JOBS[1],envelope(JOBS[1],item["native"]),
                                work_cap=10000)["status"],"rejected")

    def test_template_scope(self):
        j=JOBS[5]
        outside=l.certificate(FIELD,poly(((2,),2)),
                              [{"weight":"1","polynomial":X}],
                              [{"weight":"4","polynomial":X}])
        self.assertEqual(verify(j,envelope(j,outside),work_cap=10000)["status"],"rejected")
        j=JOBS[6]
        outside=s.certificate(FIELD,BASE,"1/2",1,[{"weight":"3/2","polynomial":X}])
        self.assertEqual(verify(j,envelope(j,outside),work_cap=10000)["status"],"rejected")

    def test_all_lanes_restart_and_native_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                # Simulate a native discovery commit before unified harvesting.
                native=d.ConservationResearch(m,MAP)
                self.assertEqual(native.step(work_cap=10000)["status"],"candidate")
                agenda=UnifiedDynamics(m,JOBS)
                before=agenda.snapshot()
                self.assertEqual(agenda.step(work_cap=0)["result"]["status"],"deferred")
                self.assertEqual(agenda.snapshot(),before)
                for _ in range(len(agenda.lanes)+1):
                    agenda.step(work_cap=100000)
                before=agenda.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                agenda=UnifiedDynamics(m,JOBS)
                self.assertEqual(agenda.snapshot(),before)
                for _ in range(3*len(agenda.lanes)):
                    agenda.step(work_cap=100000)
                for j,expected in zip(JOBS,CHECKED):
                    items=list(agenda.candidates(_digest(j)))
                    self.assertTrue(items,j["kind"])
                    for item in items:
                        self.assertEqual(item["historical_state"],"pending")
                        self.assertEqual(verify(j,item["certificate"],work_cap=100000)["status"],expected)
                items=list(agenda.candidates(_digest(JOBS[0])))
                self.assertEqual(items[0]["certificate"]["native"],d.candidate(MAP,X))
                self.assertEqual(len({i["id"] for i in items}),len(items))
                with self.assertRaises(ValueError):
                    UnifiedDynamics(m,[JOBS[0],JOBS[0]])
            finally:
                m.close()


    def test_terminal_checkpoint_cannot_escape_unified_template(self):
        # A syntactically valid and mathematically sound native certificate
        # may still be outside the unified job's declared search template.
        from remetheon.memory.theorem_memory import _json
        m=TheoremMemory(":memory:")
        try:
            j=JOBS[5]
            agenda=UnifiedDynamics(m,[j])
            jid=_digest(j)
            engine=agenda.engines[jid]
            outside=l.certificate(FIELD,poly(((2,),2)),
                                  [{"weight":"1","polynomial":X}],
                                  [{"weight":"4","polynomial":X}])
            state,_=engine._load()
            state["certificate"]=outside
            with m.db:
                m.db.execute("UPDATE lyapunov_project SET state=?,checksum=? WHERE id=?",
                             (_json(state),_digest(state),engine.project))
            self.assertEqual(agenda.step(work_cap=100000)["result"]["status"],"rejected")
            self.assertEqual(list(agenda.candidates(jid)),[])
            self.assertEqual(agenda._state(jid)[1],0)
        finally:
            m.close()


    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_fresh_native_proof(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            j=JOBS[4]
            agenda=UnifiedDynamics(m,[j])
            for _ in range(5):
                agenda.step(work_cap=100000,check_cap=20)
            item=next(agenda.candidates(_digest(j)))
            self.assertEqual(item["historical_state"],"proved")
            result=agenda.replay(_digest(j),item["id"],work_cap=100000,check_cap=20)
            self.assertEqual(result["status"],"kernel_checked",result)
            m.quarantine(result["proof"],"withdrawn")
            self.assertNotEqual(agenda.replay(_digest(j),item["id"],work_cap=100000,check_cap=20)["status"],
                                "kernel_checked")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
