import copy
import json
import unittest
from mathos.research.pnp_field_portfolio import (cycle,cycle_case,verify_cycle,graph_case,
    verify_graph,_bound,budget)
from mathos.research.pnp_field_frontier import run,audit
from remetheon.research.pnp_structural_kernel import brute


class TestFieldPortfolio(unittest.TestCase):
    def test_cycle_controls(self):
        for m in range(4,11):
            n,f,_=cycle(m)
            r=cycle_case(m)
            self.assertTrue(verify_cycle(json.loads(json.dumps(r))))
            self.assertEqual(r["decision"]=="sat",brute(n,f,budget()))
            if m%3:
                self.assertEqual(r["proof_stats"]["degree"],3)
                self.assertEqual(r["selected_field"],3)
                self.assertEqual(r["proof_stats"]["multiplications"],m)
            else:
                self.assertIsNone(r["proof_stats"])

    def test_size_parameters(self):
        a=_bound(512,256,4,32,True,"torus")
        self.assertEqual(a["ips_exponent_parameter"],[144,512])
        self.assertIsNone(a["asymptotic_odd_field_size"])
        a=_bound(360,100,8,20,True,"expander")
        self.assertEqual(a["odd_field_degree_lower"],10)
        self.assertEqual(a["ips_exponent_parameter"],[4,360])
        self.assertIsNone(a["exact_finite_size_lower"])
        self.assertEqual(a["asymptotic_odd_field_size"],"2^Omega(n)")

    def test_tamper(self):
        r=graph_case("torus",5,True)
        self.assertTrue(verify_graph(json.loads(json.dumps(r))))
        for key,value in (("selected_field",3),("decision","sat"),("input_sha256","bad")):
            with self.assertRaises(ValueError):
                verify_graph({**r,key:value})
        q=copy.deepcopy(r)
        q["bound"]["exact_finite_size_lower"]=100000
        with self.assertRaises(ValueError):
            verify_graph(q)
        q=copy.deepcopy(r)
        q["proof_stats"]["monomial_occurrences"]-=1
        with self.assertRaises(ValueError):
            verify_graph(q)
        r=cycle_case(5)
        with self.assertRaises(ValueError):
            verify_cycle({**r,"selected_field":2})

    def test_pipeline(self):
        r=run()
        self.assertEqual(r["completion"],"completed",r.get("reason"))
        self.assertTrue(audit(json.loads(json.dumps(r))))
        self.assertEqual(r["summary"]["cases"],23)
        self.assertEqual(r["summary"]["binary_refutations"],7)
        self.assertEqual(r["summary"]["ternary_refutations"],5)
        self.assertEqual(r["summary"]["sat_witnesses"],11)
        self.assertEqual(r["summary"]["positive_expander_exponent_parameters"],2)
        with self.assertRaises(ValueError):
            audit({**r,"rows":r["rows"][:-1]})
        with self.assertRaises(ValueError):
            audit({**r,"p_equals_np_established":True})


if __name__=="__main__":
    unittest.main()
