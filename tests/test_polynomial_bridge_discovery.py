import copy
import os
import tempfile
from fractions import Fraction
from pathlib import Path
import unittest

from remetheon.memory.theorem_memory import TheoremMemory
from mathos.research.operator_algebra import _encode
from mathos.research import polynomial_conservation as c
from mathos.research import invariant_transport as t
from mathos.research.polynomial_bridge_discovery import BridgeResearch,verify,prove,obligations


def poly(*terms):
    return _encode({tuple(a):Fraction(v) for a,v in terms})


SIGN=c.polynomial_map(1,[poly(((1,),-1))])
REFLECTION=c.polynomial_map(1,[poly(((0,),2),((1,),-1))])
ROTATION=c.polynomial_map(2,[poly(((0,1),-1)),poly(((1,0),1))])
NONLINEAR=c.polynomial_map(2,[poly(((2,0),1)),poly(((0,1),-1))])


class BridgeDiscoveryTests(unittest.TestCase):
    def test_resume_affine_observation_and_transfer(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.sqlite"
            m=TheoremMemory(path)
            try:
                r=BridgeResearch(m,REFLECTION,SIGN)
                before=r.snapshot()
                self.assertEqual(r.step(work_cap=0)["status"],"deferred")
                self.assertEqual(r.snapshot(),before)
                self.assertEqual(r.step(work_cap=10000)["status"],"progress")
                before=r.snapshot()
            finally:
                m.close()
            m=TheoremMemory(path)
            try:
                r=BridgeResearch(m,REFLECTION,SIGN)
                self.assertEqual(r.snapshot(),before)
                event=r.step(work_cap=10000)
                self.assertEqual(event["status"],"candidate",event)
                item=event["candidate"]
                self.assertEqual(item["bridge"]["components"],[poly(((0,),-1),((1,),1))])
                self.assertEqual(verify(REFLECTION,SIGN,item,work_cap=10000)["status"],"bridge_checked")
                self.assertEqual(list(r.candidates()),[item])
                source_integral=c.candidate(SIGN,poly(((2,),1)))
                transfer=t.transport(REFLECTION,SIGN,item["bridge"],source_integral)
                self.assertEqual(transfer["target_integral"]["polynomial"],poly(((1,),-2),((2,),1)))
                self.assertEqual(t.verify(REFLECTION,SIGN,item["bridge"],source_integral,transfer,
                                          work_cap=10000)["status"],"transport_checked")
            finally:
                m.close()

    def test_nonlinear_and_vector_bridges(self):
        m=TheoremMemory(":memory:")
        try:
            r=BridgeResearch(m,NONLINEAR,SIGN)
            for _ in range(2):
                event=r.step(work_cap=10000)
            self.assertEqual(event["status"],"candidate")
            self.assertEqual(event["candidate"]["bridge"]["components"],[poly(((0,1),1))])
            v=BridgeResearch(m,ROTATION,ROTATION)
            for _ in range(6):
                v.step(work_cap=10000)
            items=list(v.candidates())
            self.assertEqual(len(items),2)
            for item in items:
                self.assertEqual(verify(ROTATION,ROTATION,item,work_cap=10000)["status"],"bridge_checked")
                self.assertEqual(len(obligations(ROTATION,ROTATION,item)),2)
        finally:
            m.close()

    def test_tamper_and_constant_only(self):
        m=TheoremMemory(":memory:")
        try:
            r=BridgeResearch(m,REFLECTION,SIGN)
            r.step(work_cap=10000)
            item=r.step(work_cap=10000)["candidate"]
            altered=copy.deepcopy(item)
            altered["bridge"]["components"]=[poly(((1,),1))]
            self.assertEqual(verify(REFLECTION,SIGN,altered,work_cap=10000)["status"],"rejected")
            self.assertEqual(verify(NONLINEAR,SIGN,item,work_cap=10000)["status"],"rejected")
            self.assertEqual(verify(REFLECTION,SIGN,item,work_cap=0)["status"],"deferred")
            identity=c.polynomial_map(1,[poly(((1,),1))])
            translation=c.polynomial_map(1,[poly(((0,),1),((1,),1))])
            s=BridgeResearch(m,translation,identity)
            for _ in range(5):
                self.assertEqual(s.step(work_cap=10000)["status"],"progress")
            self.assertEqual(s.snapshot()["candidate_count"],0)
            with self.assertRaises(ValueError):
                BridgeResearch(m,identity,translation)
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel(self):
        m=TheoremMemory(":memory:",mathlib_root=os.environ["MATHOS_MATHLIB_ROOT"])
        try:
            r=BridgeResearch(m,REFLECTION,SIGN)
            r.step(work_cap=10000)
            item=r.step(work_cap=10000)["candidate"]
            self.assertEqual(prove(m,REFLECTION,SIGN,item,work_cap=100000,check_cap=0)["status"],"deferred")
            result=prove(m,REFLECTION,SIGN,item,work_cap=100000,check_cap=20)
            self.assertEqual(result["status"],"kernel_checked_bridge",result)
            self.assertEqual(m.replay(result["proof"])["record"]["dependencies"],result["component_proofs"])
            m.quarantine(result["component_proofs"][0],"withdrawn")
            self.assertNotEqual(prove(m,REFLECTION,SIGN,item,work_cap=100000,check_cap=20)["status"],
                                "kernel_checked_bridge")
        finally:
            m.close()


if __name__=="__main__":
    unittest.main()
