import copy
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.continuous_invariants import vector_field
from mathos.research.operator_algebra import _encode
from mathos.research import lyapunov_synthesis as l
from mathos.research.nonlinear_stability import (
    StabilityResearch, certificate, convergence_bound, initial_energy, problem, prove, verify,
)


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


def sq(w,p):
    return {"weight":str(w),"polynomial":p}


F=vector_field(2,[poly(((1,0),-1),((0,2),-1)),
                  poly(((1,1),1),((0,1),-1))])
X=poly(((1,0),1))
Y=poly(((0,1),1))
V=poly(((2,0),1),((0,2),1))
L=l.certificate(F,V,[],[sq(2,X),sq(2,Y)])
C=certificate(F,L,"2",1,[])


class NonlinearStabilityTests(unittest.TestCase):
    def test_exponential_and_tampering(self):
        result=verify(F,C,work_cap=10000)
        self.assertEqual(result["status"],"strict_dissipation_checked")
        self.assertEqual(result["comparison"],"exponential_energy")
        self.assertEqual(verify(F,C,work_cap=0)["status"],"deferred")
        for key,value in [
            ("rate","3"),("rate","0"),("rate","-1"),("rate","4/2"),
            ("power",0),("power",True),("power",2),
            ("residual",[sq(1,X)]),("field","other"),("version","other"),
        ]:
            bad=copy.deepcopy(C)
            bad[key]=value
            self.assertEqual(verify(F,bad,work_cap=10000)["status"],"rejected")
        bad=copy.deepcopy(C)
        bad["lyapunov"]["decay"]=[]
        self.assertEqual(verify(F,bad,work_cap=10000)["status"],"rejected")
        smaller=certificate(F,L,"1",1,[sq(1,X),sq(1,Y)])
        self.assertEqual(verify(F,smaller,work_cap=10000)["status"],"strict_dissipation_checked")
        energy=initial_energy(F,C,["3/2","-1/2"],work_cap=10000)
        self.assertEqual(energy["energy"],"5/2")
        self.assertEqual(initial_energy(F,C,["1"],work_cap=10000)["status"],"rejected")
        self.assertEqual(initial_energy(F,C,["2/2","0"],work_cap=10000)["status"],"rejected")
        result=convergence_bound(F,C,"4","3/2",work_cap=10000)
        self.assertEqual(result["upper"],"1")
        self.assertEqual(result["power"],1)
        self.assertEqual(convergence_bound(F,C,"0","1",work_cap=10000)["upper"],"0")
        self.assertEqual(convergence_bound(F,C,"4","0",work_cap=10000)["upper"],"4")
        self.assertEqual(convergence_bound(F,C,"4","-1",work_cap=10000)["status"],"rejected")
        self.assertEqual(convergence_bound(F,C,"4","1",work_cap=0)["status"],"deferred")

    def test_algebraic_decay(self):
        f=vector_field(1,[poly(((3,),-1))])
        v=poly(((2,),1))
        base=l.certificate(f,v,[],[sq(2,v)])
        item=certificate(f,base,"2",2,[])
        self.assertEqual(verify(f,item,work_cap=10000)["comparison"],"algebraic_energy")
        result=convergence_bound(f,item,"4","3/2",work_cap=10000)
        self.assertEqual(result["upper"],"4/13")
        self.assertEqual(result["power"],1)
        with self.assertRaises(ValueError):
            certificate(f,base,"1",1,[])
        f=vector_field(1,[poly(((5,),-1))])
        base=l.certificate(f,v,[],[sq(2,poly(((3,),1)))])
        item=certificate(f,base,"2",3,[])
        result=convergence_bound(f,item,"2","1",work_cap=10000)
        self.assertEqual(result["power"],2)
        self.assertEqual(result["upper"],"4/17")

    def test_restart_rate_search_and_exhaustion(self):
        p=problem(F,L,["1","3","2"])
        self.assertEqual(p["rates"],["3","2","1"])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                r=StabilityResearch(m,p)
                before=r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"],"deferred")
                self.assertEqual(r.snapshot(),before)
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                before=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                r=StabilityResearch(m,p)
                self.assertEqual(r.snapshot(),before)
                result=r.step(work_cap=10000)
                self.assertEqual(result["status"],"found")
                self.assertEqual(result["certificate"],C)
                self.assertEqual(r.step(work_cap=10000)["certificate"],C)
                zero=vector_field(1,[[]])
                base=l.certificate(zero,poly(((2,),1)),[],[])
                r=StabilityResearch(m,problem(zero,base,["1"]))
                self.assertEqual(r.step(work_cap=10000)["status"],"exhausted")
                self.assertEqual(r.step(work_cap=10000)["tested"],1)
            finally:
                m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_ring_replay(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            self.assertEqual(prove(m,F,C,work_cap=100000,check_cap=0)["status"],"deferred")
            result=prove(m,F,C,work_cap=100000,check_cap=40)
            self.assertEqual(result["status"],"kernel_checked_identities",result)
            m.quarantine(result["component_proofs"][-1],"withdrawn")
            self.assertNotEqual(prove(m,F,C,work_cap=100000,check_cap=40)["status"],
                                "kernel_checked_identities")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
