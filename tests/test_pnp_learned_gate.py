import unittest
from remetheon.research.pnp_learned_gate import learn,validate
from remetheon.research.pnp_budget_scheduler import solve
from remetheon.research.pnp_proof_library import Index
from remetheon.research.pnp_structural_kernel import Budget

class TestLearnedGate(unittest.TestCase):
    def test_train_and_discovery(self):
        a={"features":{"new_units":0,"new_cores":0},"status":"not_found",
           "attempts":[{"route":"raw","work":10}]}
        rows=[{"arms":{"adaptive":a}} for _ in range(6)]
        c,s=learn(rows)
        self.assertEqual(c,("units0_cores0",))
        self.assertEqual(s[c[0]]["fallback_work"],60)
        self.assertEqual(learn(rows[:5])[0],())
        self.assertEqual(learn(rows+[{"arms":{"adaptive":{**a,"status":"verified"}}}])[0],())
        x={"gate_bucket":c[0],"status":"not_found","work":100}
        y={"gate_bucket":c[0],"status":"abstained","work":10}
        discovery=[{"arms":{"ungated":x,"gated":y}} for _ in range(3)]
        self.assertEqual(validate(c,discovery)[0],c)
        self.assertEqual(validate(c,discovery[:2])[0],())
        self.assertEqual(validate(c,discovery+[{"arms":{"ungated":{**x,"status":"verified"},"gated":y}}])[0],())

    def test_actual_abstention_and_success(self):
        f=[(1,2,3)]
        r=solve(3,f,Index([]),Budget(),skip_buckets=("units0_cores0",))
        self.assertEqual(r["status"],"abstained")
        self.assertEqual(r["gate_bucket"],"units0_cores0")
        self.assertNotIn("proof",r)
        self.assertEqual([x["route"] for x in r["attempts"]],["prefix","schema","plan"])
        raw=solve(3,f,Index([]),Budget())
        self.assertNotIn("gate_bucket",raw)
        self.assertEqual(raw["status"],"not_found")
        r=solve(1,[(1,),(-1,)],Index([]),Budget(),skip_buckets=("units0_cores0",))
        self.assertEqual(r["status"],"verified")
        self.assertIsNone(r["gate_bucket"])

if __name__=="__main__":
    unittest.main()
