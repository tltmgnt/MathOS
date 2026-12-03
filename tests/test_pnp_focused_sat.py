import copy
import json
import random
import unittest
from remetheon.research import pnp_focused_sat as focused
from remetheon.research import pnp_focused_sat_portfolio as portfolio
from remetheon.research.pnp_focused_sat_controls import controls
from remetheon.research.pnp_focused_sat_external import manifest
from remetheon.research.pnp_conflict_frontier import bitset20
from remetheon.research.pnp_unified_portfolio import DEFAULT_PLANS


class FocusedTests(unittest.TestCase):
    def test_random_soundness(self):
        rng=random.Random(192915)
        for n in range(1,9):
            for _ in range(30):
                # Includes duplicates and tautologies, whose occurrence
                # counts must remain exact even during a flip.
                f=[[rng.choice((-1,1))*rng.randint(1,n) for j in range(rng.randrange(1,4))]
                   for i in range(rng.randrange(1,20))]
                r=focused.attempt(n,f,2000,5)
                if r["decision"]=="sat":
                    self.assertTrue(bitset20(n,f))
                else:
                    self.assertEqual(r["decision"],"unknown")
                focused.replay(n,f,json.loads(json.dumps(r)),2000)

    def test_forgery_and_exhaustion(self):
        f=[[1],[-1]]
        r=focused.attempt(1,f,1000,5)
        self.assertEqual(r["decision"],"unknown")
        self.assertEqual(focused.attempt(1,[[]],1000,5)["status"],"empty_clause")
        self.assertEqual(focused.attempt(1,[[1]],1,5)["status"],"resource_exhausted")
        r=focused.attempt(2,[[1],[-1,2],[1,1,-1]],1000,5)
        self.assertEqual(r["decision"],"sat")
        for k,v in (("seed",42),("decision","unsat"),("work_steps",-1)):
            q=copy.deepcopy(r)
            q[k]=v
            with self.assertRaises(ValueError):
                focused.replay(2,[[1],[-1,2],[1,1,-1]],q,1000)
        q=copy.deepcopy(r)
        q["proof"]["certificate"]=[False,False]
        with self.assertRaises(ValueError):
            focused.replay(2,[[1],[-1,2],[1,1,-1]],q,1000)

    def test_eligible_controls(self):
        a,b=controls()[-2:]
        for c in (a,b):
            self.assertTrue(portfolio.eligible(c["n"],c["clauses"]))
        r=focused.attempt(b["n"],b["clauses"],10000,5)
        self.assertEqual(r["decision"],"unknown")
        self.assertFalse(portfolio.eligible(2,[[1,2]]))

    def test_bindings(self):
        policy={"order":[{"plan":list(x),"suggested_cap":50000} for x in DEFAULT_PLANS]}
        plan=["min_product",8]
        for mode in portfolio.MODES:
            r=portfolio.solve(2,[[1,2]],policy,plan,mode=mode)
            self.assertEqual(r["decision"],"sat")
            portfolio.verify(2,[[1,2]],policy,plan,json.loads(json.dumps(r)),mode=mode)
            q=copy.deepcopy(r)
            q["mode"]="forged"
            with self.assertRaises(ValueError):
                portfolio.verify(2,[[1,2]],policy,plan,q,mode=mode)

    def test_manifest(self):
        m=manifest()["cases"]
        self.assertEqual(len(m),80)
        self.assertEqual(len({c["blob"] for c in m}),80)
        self.assertEqual(sum(c["group"]=="aim_sat_fresh" for c in m),4)
        self.assertEqual(sum(c["group"]=="aim_unsat_fresh" for c in m),4)


if __name__=="__main__":
    unittest.main()
