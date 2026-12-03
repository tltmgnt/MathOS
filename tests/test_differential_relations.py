import copy
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.continuous_invariants import vector_field
from mathos.research.differential_relations import (
    DifferentialRelationResearch, candidate, problem, prove, verify,
)
from mathos.research.operator_algebra import _encode


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


OSC = problem(vector_field(2,[poly(((0,1),1)),poly(((1,0),-1))]),poly(((1,0),1)))
OSC_OP = poly(((0,),1),((2,),1))
CUBIC = problem(vector_field(2,[poly(((0,0),1)),poly(((2,0),3))]),poly(((0,1),1)))


class DifferentialRelationTests(unittest.TestCase):
    def test_restart_and_oscillator(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                r=DifferentialRelationResearch(m,OSC)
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
                r=DifferentialRelationResearch(m,OSC)
                self.assertEqual(r.snapshot(),before)
                result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"closed")
                self.assertEqual(result["processed_order"],2)
                item=result["certificate"]
                self.assertEqual(item["operator"],OSC_OP)
                self.assertEqual(verify(OSC,item,work_cap=10000)["status"],"relation_checked")
                self.assertEqual(r.step(work_cap=10000)["certificate"],item)
                self.assertTrue(r.snapshot()["closed"])
            finally:
                m.close()

    def test_finite_and_growing_spaces(self):
        m=TheoremMemory(":memory:")
        try:
            cases=[
                (CUBIC,4,poly(((4,),1))),
                (problem(vector_field(1,[poly(((1,),Fraction(1,2)))]),poly(((1,),1))),
                 1,poly(((0,),-1),((1,),2))),
                (problem(vector_field(1,[[]]),poly(((1,),1))),1,poly(((1,),1))),
                (problem(vector_field(1,[poly(((2,),1))]),poly(((0,),5))),
                 1,poly(((1,),1))),
            ]
            for p,order,op in cases:
                r=DifferentialRelationResearch(m,p)
                for _ in range(order):
                    self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"closed")
                self.assertEqual(result["certificate"]["operator"],op)
                self.assertEqual(verify(p,result["certificate"],work_cap=10000)["order"],order)
            p=problem(vector_field(1,[poly(((2,),1))]),poly(((1,),1)))
            r=DifferentialRelationResearch(m,p)
            for _ in range(8):
                self.assertEqual(r.step(work_cap=100000)["status"],"progress")
            self.assertFalse(r.snapshot()["closed"])
            self.assertEqual(r.snapshot()["rank"],8)
        finally:
            m.close()

    def test_binding_normalization_and_tamper(self):
        item=candidate(OSC,OSC_OP)
        self.assertEqual(verify(OSC,item,work_cap=0)["status"],"deferred")
        self.assertEqual(verify(CUBIC,item,work_cap=10000)["status"],"rejected")
        bad=copy.deepcopy(item)
        bad["operator"]=poly(((0,),2),((2,),1))
        self.assertEqual(verify(OSC,bad,work_cap=10000)["status"],"rejected")
        bad=copy.deepcopy(item)
        bad["version"]="other"
        self.assertEqual(verify(OSC,bad,work_cap=10000)["status"],"rejected")
        for op in [[],poly(((0,),1)),poly(((0,),2),((2,),2)),
                   poly(((0,),-1),((2,),-1)),poly(((2,),Fraction(1,2)))]:
            with self.assertRaises(ValueError):
                candidate(OSC,op)
        with self.assertRaises(ValueError):
            problem(OSC["field"],[])
        # A nonminimal annihilator is valid; certificate replay does not certify minimality.
        larger=candidate(OSC,poly(((1,),1),((3,),1)))
        self.assertEqual(verify(OSC,larger,work_cap=10000)["status"],"relation_checked")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_ring_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            item=candidate(OSC,OSC_OP)
            self.assertEqual(prove(m,OSC,item,work_cap=100000,check_cap=0)["status"],"deferred")
            result=prove(m,OSC,item,work_cap=100000,check_cap=20)
            self.assertEqual(result["status"],"kernel_checked",result)
            m.quarantine(result["proof"],"withdrawn")
            self.assertNotEqual(prove(m,OSC,item,work_cap=100000,check_cap=20)["status"],
                                "kernel_checked")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
