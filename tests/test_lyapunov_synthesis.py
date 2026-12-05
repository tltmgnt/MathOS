import copy
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.continuous_invariants import vector_field
from mathos.research.operator_algebra import _encode
from mathos.research.lyapunov_synthesis import (
    LyapunovResearch, certificate, problem, prove, verify,
)


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


def sq(w,p):
    return {"weight":str(w),"polynomial":p}


NONLINEAR=vector_field(2,[poly(((1,0),-1),((0,2),-1)),
                          poly(((1,1),1),((0,1),-1))])
ENERGY=poly(((2,0),1),((0,2),1))
X=poly(((1,0),1))
Y=poly(((0,1),1))
COUPLED=vector_field(2,[poly(((1,0),-1),((0,1),3)),poly(((0,1),-1))])


class LyapunovTests(unittest.TestCase):
    def test_nonlinear_and_tampering(self):
        item=certificate(NONLINEAR,ENERGY,[],[sq(2,X),sq(2,Y)])
        self.assertEqual(verify(NONLINEAR,item,work_cap=10000)["status"],"lyapunov_checked")
        self.assertEqual(verify(NONLINEAR,item,work_cap=0)["status"],"deferred")
        self.assertEqual(verify(COUPLED,item,work_cap=10000)["status"],"rejected")
        for key,value in [
            ("decay",[sq(-2,X),sq(2,Y)]),
            ("decay",[sq(1,X),sq(2,Y)]),
            ("polynomial",poly(((0,0),1),((2,0),1),((0,2),1))),
            ("polynomial",poly(((2,0),1))),
            ("version","other"),
        ]:
            bad=copy.deepcopy(item)
            bad[key]=value
            self.assertEqual(verify(NONLINEAR,bad,work_cap=10000)["status"],"rejected")
        with self.assertRaises(ValueError):
            problem(vector_field(1,[poly(((0,),1))]))
        with self.assertRaises(ValueError):
            problem(NONLINEAR,[[1,0]])
        m=TheoremMemory(":memory:")
        try:
            result=LyapunovResearch(m,problem(NONLINEAR)).step(work_cap=10000)
            self.assertEqual(result["status"],"found")
            self.assertEqual(result["certificate"]["polynomial"],ENERGY)
        finally:
            m.close()

    def test_weight_search_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.sqlite"
            p=problem(COUPLED,max_weight=3)
            m=TheoremMemory(path)
            try:
                r=LyapunovResearch(m,p)
                before=r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"],"deferred")
                self.assertEqual(r.snapshot(),before)
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                before=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                r=LyapunovResearch(m,p)
                self.assertEqual(r.snapshot(),before)
                result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"found")
                item=result["certificate"]
                self.assertEqual(item["polynomial"],poly(((2,0),1),((0,2),3)))
                self.assertEqual(verify(COUPLED,item,work_cap=10000)["status"],"lyapunov_checked")
                self.assertEqual(r.step(work_cap=10000)["certificate"],item)
            finally:
                m.close()

    def test_higher_degree_zero_and_exhaustion(self):
        m=TheoremMemory(":memory:")
        try:
            field=vector_field(1,[poly(((3,),-1))])
            r=LyapunovResearch(m,problem(field,[[1],[2]],max_weight=1))
            result=r.step(work_cap=10000)
            self.assertEqual(result["status"],"found")
            self.assertEqual(result["certificate"]["polynomial"],poly(((2,),1),((4,),1)))
            self.assertEqual(verify(field,result["certificate"],work_cap=10000)["status"],
                             "lyapunov_checked")
            zero=vector_field(1,[[]])
            result=LyapunovResearch(m,problem(zero)).step(work_cap=10000)
            self.assertEqual(result["certificate"]["decay"],[])
            self.assertEqual(verify(zero,result["certificate"],work_cap=10000)["status"],
                             "lyapunov_checked")
            unstable=vector_field(1,[poly(((1,),1))])
            r=LyapunovResearch(m,problem(unstable,max_weight=2))
            self.assertEqual(r.step(work_cap=10000)["status"],"progress")
            result=r.step(work_cap=10000)
            self.assertEqual(result["status"],"exhausted")
            self.assertIsNone(result["certificate"])
            self.assertEqual(r.step(work_cap=10000)["tested"],2)
            # Explicit non-diagonal positive V is accepted independently of synthesis.
            zero2=vector_field(2,[[],[]])
            mixed=poly(((2,0),2),((0,2),2),((1,1),2))
            item=certificate(zero2,mixed,[sq(1,poly(((1,0),1),((0,1),1)))],[])
            self.assertEqual(verify(zero2,item,work_cap=10000)["status"],"lyapunov_checked")
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_ring_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            item=certificate(NONLINEAR,ENERGY,[],[sq(2,X),sq(2,Y)])
            self.assertEqual(prove(m,NONLINEAR,item,work_cap=100000,check_cap=0)["status"],
                             "deferred")
            result=prove(m,NONLINEAR,item,work_cap=100000,check_cap=30)
            self.assertEqual(result["status"],"kernel_checked_identities",result)
            m.quarantine(result["component_proofs"][0],"withdrawn")
            self.assertNotEqual(prove(m,NONLINEAR,item,work_cap=100000,check_cap=30)["status"],
                                "kernel_checked_identities")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
