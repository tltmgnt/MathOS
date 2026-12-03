import copy
import json
import unittest
from remetheon.research import pnp_domain_first_portfolio as p
from remetheon.research import pnp_color_domain as domain
from remetheon.research.pnp_domain_first_controls import controls
from remetheon.research.pnp_domain_first_external import manifest
from remetheon.research.pnp_unified_portfolio import DEFAULT_PLANS


class DomainFirstTests(unittest.TestCase):
    def test_controls_and_shape(self):
        for c in controls():
            n,f=c["n"],c["clauses"]
            self.assertTrue(p.baseline.eligible(n,f))
            r=domain.attempt(n,f,100000,5)
            if c["id"]=="domain_partial_edge":
                self.assertEqual(r["status"],"unrecognized")
            elif c["expected"]:
                self.assertEqual(r["decision"],"sat")
            else:
                self.assertEqual(r["decision"],"unknown")
            domain.replay(n,f,json.loads(json.dumps(r)),100000)

    def test_portfolio_bindings(self):
        policy={"order":[{"plan":list(x),"suggested_cap":50000} for x in DEFAULT_PLANS]}
        plan=["min_product",8]
        c=controls()[0]
        for n,f in ((c["n"],c["clauses"]),(2,[[1,2]])):
            for mode in p.MODES:
                r=p.solve(n,f,policy,plan,mode=mode)
                self.assertEqual(r["decision"],"sat")
                p.verify(n,f,policy,plan,json.loads(json.dumps(r)),mode=mode)
                q=copy.deepcopy(r)
                q["mode"]="forged"
                with self.assertRaises(ValueError):
                    p.verify(n,f,policy,plan,q,mode=mode)
                q=copy.deepcopy(r)
                q["work_steps"]+=1
                with self.assertRaises(ValueError):
                    p.verify(n,f,policy,plan,q,mode=mode)

    def test_quota_and_manifest(self):
        self.assertEqual(p.quota("candidate",100000,5),(90000,4.5))
        self.assertEqual(p.quota("domain_first_45",100000,5),(45000,2.25))
        m=manifest()["cases"]
        self.assertEqual(len(m),72)
        self.assertEqual(len({c["blob"] for c in m}),72)
        self.assertEqual(sum(c["group"]=="flat_next" for c in m),8)


if __name__=="__main__":
    unittest.main()
