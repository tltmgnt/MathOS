import copy
import json
import itertools
import unittest
from mathos.research.pnp_multicharacteristic import (
    flow,ternary_checks,instance,certify,verify,budget,_bound)
from mathos.research.pnp_multicharacteristic_frontier import run,audit
from remetheon.research.pnp_structural_kernel import brute


class TestMultiCharacteristic(unittest.TestCase):
    def test_small_oriented_flow(self):
        edges=((0,1),(1,2),(2,0))
        for odd in (False,True):
            f,rows,charges=flow(edges,3,odd)
            t=ternary_checks(edges,3,f,rows,charges,budget())
            self.assertEqual(t["constant"],2 if odd else 0)
            self.assertEqual(t["degree_upper"],3)
            self.assertEqual(brute(9,f,budget()),not odd)
            with self.assertRaises(ValueError):
                ternary_checks(edges,3,f[:-1],rows,charges,budget())

    def test_guard_and_bounds(self):
        n,f,*_=instance("torus",7,True,True)
        self.assertEqual(n,393)
        self.assertEqual(max(map(len,f)),5)
        a=_bound(n,14,5,True,"torus")
        self.assertEqual(a["fixed_field_degree_lower"],7)
        self.assertEqual(a["ips_exponent_parameter"],[4,393])
        self.assertIsNone(a["asymptotic_fixed_field_size"])
        a=_bound(97,2,9,True,"expander")
        self.assertEqual(a["ips_exponent_parameter"],[0,97])
        self.assertIsNone(a["exact_finite_size_lower"])
        self.assertEqual(a["asymptotic_fixed_field_size"],"2^Omega(n)")

    def test_tampering(self):
        r=certify("torus",5,True,True)
        self.assertTrue(verify(json.loads(json.dumps(r))))
        for key,value in (("branch_fields",[2,2]),("decision","sat"),("input_sha256","bad")):
            with self.assertRaises(ValueError):
                verify({**r,key:value})
        q=copy.deepcopy(r)
        q["ternary_checks"]["constant"]=0
        with self.assertRaises(ValueError):
            verify(q)
        q=copy.deepcopy(r)
        q["bound"]["exact_finite_size_lower"]=1000
        with self.assertRaises(ValueError):
            verify(q)
        a=certify("torus",5,True,False)
        with self.assertRaises(ValueError):
            verify({**a,"model":[False]*a["variables"]})

    def test_pipeline(self):
        r=run()
        self.assertEqual(r["completion"],"completed",r.get("reason"))
        self.assertTrue(audit(json.loads(json.dumps(r))))
        self.assertEqual(r["summary"]["cases"],20)
        self.assertEqual(r["summary"]["mixed_field_refutations"],5)
        self.assertEqual(r["summary"]["sat_witnesses"],15)
        self.assertEqual(r["summary"]["positive_size_parameters"],2)
        self.assertEqual(r["summary"]["max_variables"],393)
        with self.assertRaises(ValueError):
            audit({**r,"rows":r["rows"][:-1]})
        with self.assertRaises(ValueError):
            audit({**r,"p_not_equals_np_established":True})


if __name__=="__main__":
    unittest.main()
