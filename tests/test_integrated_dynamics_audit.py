"""Negative controls for the independent developer audit oracle."""
import copy
import unittest

from mathos.research import continuous_invariants as c
from mathos.research import lyapunov_synthesis as l
from mathos.research import unified_dynamics as u
from mathos.research.integrated_dynamics_audit import _poly, fixtures, oracle


class IntegratedDynamicsAuditTests(unittest.TestCase):
    def test_fixture_rosters(self):
        cases=fixtures()
        self.assertEqual(len(cases),2)
        self.assertEqual(sum(steps for _,_,steps in cases),400)
        self.assertTrue(all(p["evidence"]=="exact" for _,p,_ in cases))

    def test_oracle_rejects_noninvariant_even_without_native_verifier(self):
        x=_poly(((1,),1))
        f=c.vector_field(1,[x])
        j=u.job("continuous_invariant",f)
        item={"native":{"polynomial":x}}
        with self.assertRaisesRegex(ValueError,"oracle continuous invariant"):
            oracle(j,item)
        f=c.vector_field(1,[[]])
        oracle(u.job("continuous_invariant",f),item)

    def test_oracle_rejects_dissipation_and_negative_weight(self):
        x=_poly(((1,),1))
        v=_poly(((2,),1))
        f=c.vector_field(1,[_poly(((1,),-1))])
        j=u.job("lyapunov",l.problem(f,max_weight=1))
        native=l.certificate(f,v,[],[{"weight":"2","polynomial":x}])
        item=u.envelope(j,native)
        oracle(j,item)
        bad=copy.deepcopy(item)
        bad["native"]["decay"][0]["weight"]="1"
        with self.assertRaisesRegex(ValueError,"oracle decay"):
            oracle(j,bad)
        bad["native"]["decay"][0]["weight"]="-2"
        with self.assertRaisesRegex(ValueError,"nonpositive"):
            oracle(j,bad)


if __name__=="__main__":
    unittest.main()
