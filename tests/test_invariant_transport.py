import copy
import os
import unittest
from fractions import Fraction
from unittest.mock import patch

from remetheon.memory.theorem_memory import TheoremMemory
from remetheon.memory.mathlib_adapter import contract
from mathos.research.operator_algebra import _encode
from mathos.research import polynomial_conservation as c
from mathos.research.invariant_transport import bridge,transport,verify,obligations,prove


def poly(*terms):
    return _encode({tuple(m):Fraction(v) for m,v in terms})


SOURCE=c.polynomial_map(1,[poly(((1,),-1))])
INTEGRAL=c.candidate(SOURCE,poly(((2,),1)))
TARGET=c.polynomial_map(2,[poly(((1,0),-1)),poly(((0,1),1))])
BRIDGE=bridge(2,1,[poly(((1,1),1))])


class InvariantTransportTests(unittest.TestCase):
    def test_dimension_changing_transport(self):
        item=transport(TARGET,SOURCE,BRIDGE,INTEGRAL)
        self.assertEqual(item["target_integral"]["polynomial"],poly(((2,2),1)))
        self.assertEqual(verify(TARGET,SOURCE,BRIDGE,INTEGRAL,item,work_cap=100000)["status"],
                         "transport_checked")
        self.assertEqual(c.verify(TARGET,item["target_integral"],work_cap=100000)["status"],
                         "invariant_checked")
        self.assertEqual(verify(TARGET,SOURCE,BRIDGE,INTEGRAL,item,work_cap=0)["status"],"deferred")
        self.assertEqual(len(obligations(TARGET,SOURCE,BRIDGE,INTEGRAL,item)),3)

    def test_offset_normalization(self):
        s=c.polynomial_map(1,[poly(((0,),2),((1,),-1))])
        p=c.candidate(s,poly(((2,),1),((1,),-2)))
        h=bridge(1,1,[poly(((0,),1),((1,),1))])
        item=transport(SOURCE,s,h,p)
        self.assertEqual(item["target_integral"]["polynomial"],poly(((2,),1)))

    def test_bad_bridge_and_tamper(self):
        item=transport(TARGET,SOURCE,BRIDGE,INTEGRAL)
        bad=bridge(2,1,[poly(((0,1),1))])
        with self.assertRaises(ValueError):
            transport(TARGET,SOURCE,bad,INTEGRAL)
        with self.assertRaises(ValueError):
            transport(TARGET,SOURCE,bridge(2,1,[[]]),INTEGRAL)
        wrong=c.candidate(SOURCE,poly(((1,),1)))
        with self.assertRaises(ValueError):
            transport(TARGET,SOURCE,BRIDGE,wrong)
        altered=copy.deepcopy(item)
        altered["target_integral"]["polynomial"]=poly(((2,0),1))
        self.assertEqual(verify(TARGET,SOURCE,BRIDGE,INTEGRAL,altered,work_cap=100000)["status"],
                         "rejected")

    def _kernel(self,root):
        m=TheoremMemory(":memory:",mathlib_root=root)
        try:
            item=transport(TARGET,SOURCE,BRIDGE,INTEGRAL)
            self.assertEqual(prove(m,TARGET,SOURCE,BRIDGE,INTEGRAL,item,
                                   work_cap=100000,check_cap=0)["status"],"deferred")
            result=prove(m,TARGET,SOURCE,BRIDGE,INTEGRAL,item,work_cap=100000,check_cap=30)
            self.assertEqual(result["status"],"kernel_checked_transport_bundle",result)
            body=m.replay(result["proof"])["record"]
            self.assertEqual(body["dependencies"],
                             [result["source_proof"],*result["bridge_proofs"],result["target_proof"]])
            self.assertEqual(body["recipe"]["rule"],"ordered_conjunction")
            m.quarantine(result["source_proof"],"withdrawn")
            self.assertNotEqual(prove(m,TARGET,SOURCE,BRIDGE,INTEGRAL,item,
                                      work_cap=100000,check_cap=30)["status"],
                                "kernel_checked_transport_bundle")
        finally:
            m.close()

    @unittest.skipUnless(os.getenv("MATHOS_MATHLIB_ROOT"),"requires pinned Mathlib")
    def test_actual_kernel(self):
        self._kernel(os.environ["MATHOS_MATHLIB_ROOT"])


if __name__=="__main__":
    unittest.main()
