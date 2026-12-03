import copy
import os
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction
from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.operator_algebra import _encode
from mathos.research.polynomial_conservation import polynomial_map
from mathos.research.observable_closure import problem,ObservableClosure,verify,prove


def poly(*terms):
    return _encode({tuple(a):Fraction(v) for a,v in terms})


SHEAR=polynomial_map(2,[poly(((1,0),1)),poly(((0,1),1),((2,0),1))])
P=problem(SHEAR,[poly(((0,1),1))])


class ObservableClosureTests(unittest.TestCase):
    def test_resume_nonlinear_shear(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                r=ObservableClosure(m,P)
                before=r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"],"deferred")
                self.assertEqual(r.snapshot(),before)
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                self.assertEqual(r.step(work_cap=10000)["dimension"],2)
                before=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                r=ObservableClosure(m,P)
                self.assertEqual(r.snapshot(),before)
                result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"closed")
                item=result["certificate"]
                self.assertEqual(item["basis"],[poly(((0,1),1)),poly(((2,0),1))])
                self.assertEqual(item["linear_system"]["components"],
                                 [poly(((1,0),1),((0,1),1)),poly(((0,1),1))])
                self.assertEqual(verify(P,item,work_cap=10000)["status"],"closure_checked")
                self.assertEqual(r.step(work_cap=10000)["certificate"],item)
                self.assertEqual(verify(P,item,work_cap=0)["status"],"deferred")
                tampered=copy.deepcopy(item)
                tampered["action_rows"][0]=[]
                self.assertEqual(verify(P,tampered,work_cap=10000)["status"],"rejected")
                tampered=copy.deepcopy(item)
                tampered["seed_rows"][0]=[]
                self.assertEqual(verify(P,tampered,work_cap=10000)["status"],"rejected")
            finally:
                m.close()

    def test_growing_space_and_dependent_seeds(self):
        m=TheoremMemory(":memory:")
        try:
            f=polynomial_map(1,[poly(((2,),1))])
            r=ObservableClosure(m,problem(f,[poly(((1,),1))]))
            for _ in range(6):
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
            self.assertEqual(r.snapshot()["dimension"],6)
            self.assertFalse(r.snapshot()["closed"])
            p=problem(SHEAR,[poly(((2,0),1)),poly(((2,0),3))])
            r=ObservableClosure(m,p)
            for _ in range(3):
                result=r.step(work_cap=10000)
            self.assertEqual(result["status"],"closed")
            self.assertEqual(result["dimension"],1)
            self.assertEqual(verify(p,result["certificate"],work_cap=10000)["status"],"closure_checked")
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_bridge(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            r=ObservableClosure(m,P)
            for _ in range(3):
                item=r.step(work_cap=10000)["certificate"]
            self.assertEqual(prove(P,item,m,work_cap=100000,check_cap=0)["status"],"deferred")
            result=prove(P,item,m,work_cap=100000,check_cap=30)
            self.assertEqual(result["status"],"kernel_checked_bridge",result)
            m.quarantine(result["component_proofs"][0],"withdrawn")
            self.assertNotEqual(prove(P,item,m,work_cap=100000,check_cap=30)["status"],
                                "kernel_checked_bridge")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
