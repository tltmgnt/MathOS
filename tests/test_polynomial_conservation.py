import copy
import os
import tempfile
from pathlib import Path
from fractions import Fraction
import unittest
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.mathlib_adapter import contract
from mathos.research.operator_algebra import _encode,_decode
from mathos.research.polynomial_conservation import (
    polynomial_map,candidate,verify,prove,ConservationResearch,_next,
)


def poly(*terms):
    return _encode({tuple(m):Fraction(c) for m,c in terms})


ROTATION=polynomial_map(2,[poly(((0,1),-1)),poly(((1,0),1))])
ENERGY=poly(((0,2),1),((2,0),1))
SHEAR=polynomial_map(2,[poly(((1,0),1)),poly(((0,1),1),((2,0),1))])
TRANSLATION=polynomial_map(1,[poly(((1,),1),((0,),1))])


class PolynomialConservationTests(unittest.TestCase):
    def test_rotation_and_tamper(self):
        item=candidate(ROTATION,ENERGY)
        self.assertEqual(verify(ROTATION,item,work_cap=10000)["status"],"invariant_checked")
        self.assertEqual(verify(ROTATION,item,work_cap=0)["status"],"deferred")
        self.assertEqual(verify(SHEAR,item,work_cap=10000)["status"],"rejected")
        forged=copy.deepcopy(item)
        forged["polynomial"]=poly(((2,0),1))
        self.assertEqual(verify(ROTATION,forged,work_cap=10000)["status"],"rejected")
        with self.assertRaises(ValueError):
            candidate(ROTATION,poly(((0,0),1)))

    def test_resume_and_renewal(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                r=ConservationResearch(m,ROTATION)
                before=r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"],"deferred")
                self.assertEqual(r.snapshot(),before)
                for _ in range(2):
                    self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                snapshot=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                r=ConservationResearch(m,ROTATION)
                self.assertEqual(r.snapshot(),snapshot)
                for _ in range(3):
                    result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"candidate",result)
                self.assertEqual(result["candidate"]["polynomial"],ENERGY)
                self.assertEqual(r.snapshot()["next"],[0,3])
                self.assertEqual(r.snapshot()["rank"],4)
                self.assertEqual(list(r.candidates()),[result["candidate"]])
                for _ in range(9):
                    r.step(work_cap=100000)
                self.assertGreater(r.snapshot()["candidate_count"],1)
                for item in r.candidates():
                    self.assertEqual(verify(ROTATION,item,work_cap=100000)["status"],"invariant_checked")
            finally:
                m.close()

    def test_nonlinear_and_no_candidate(self):
        m=TheoremMemory(":memory:")
        try:
            r=ConservationResearch(m,SHEAR)
            for _ in range(5):
                r.step(work_cap=10000)
            found=[_decode(c["polynomial"],2) for c in r.candidates()]
            self.assertIn({(1,0):Fraction(1)},found)
            self.assertIn({(2,0):Fraction(1)},found)
            t=ConservationResearch(m,TRANSLATION)
            for _ in range(5):
                self.assertEqual(t.step(work_cap=10000)["status"],"progress")
            self.assertEqual(t.snapshot()["next"],[6])
            self.assertEqual(t.snapshot()["candidate_count"],0)
        finally:
            m.close()

    def test_cursor(self):
        m=(0,0,2)
        seq=[]
        for _ in range(6):
            seq.append(m)
            m=_next(m)
        self.assertEqual(seq,[(0,0,2),(0,1,1),(0,2,0),(1,0,1),(1,1,0),(2,0,0)])
        self.assertEqual(m,(0,0,3))

    def _kernel(self,root):
        m=TheoremMemory(":memory:",mathlib_root=root)
        try:
            for problem,item in ((ROTATION,candidate(ROTATION,ENERGY)),
                                 (SHEAR,candidate(SHEAR,poly(((2,0),1))))):
                self.assertEqual(prove(m,problem,item,work_cap=100000,check_cap=0)["status"],"deferred")
                result=prove(m,problem,item,work_cap=100000,check_cap=2)
                self.assertEqual(result["status"],"kernel_checked",result)
                self.assertEqual(m.replay(result["proof"])["evidence"]["id"],result["goal"])
                m.quarantine(result["proof"],"withdrawn")
                self.assertNotEqual(prove(m,problem,item,work_cap=100000,check_cap=2)["status"],"kernel_checked")
        finally:
            m.close()

    def test_simulated_kernel(self):
        with patch("remetheon.memory.mathlib_adapter.check",
                   side_effect=lambda g,**kw:{**contract(g),"status":"kernel_checked"}):
            self._kernel("/simulated")

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel(self):
        self._kernel(os.environ["MATHOS_MATHLIB_ROOT"])


if __name__=="__main__":
    unittest.main()
