import json
import unittest
from fractions import Fraction as Q
from mathos.research.analytic_intervals import unpack
from mathos.research import semialgebraic_certificates as s


def t(power,a=1):
    return {"powers":[power],"coefficient":str(a)}


def block(ids,a=1,z=0):
    return {"constraints":ids,"monomials":[[z]],"gram":[[a]]}


def proof(*blocks):
    return {"blocks":list(blocks),"multipliers":[]}


def shear(a=1):
    return [{"k":[k,0,0],"j":0,"u":[[0,0],[a,0],[0,0]]} for k in (-1,1)]


class SemialgebraicTests(unittest.TestCase):
    def test_product_and_replay(self):
        g=[[t(1)],[t(0),t(1,-1)]]
        f=[t(1),t(2,-1)]
        b=[block([0,1])]
        c=s.certificate(1,g,[],f,b,[])
        self.assertEqual(c["status"],"nonnegative_on_set")
        self.assertTrue(s.replay(1,g,[],f,json.loads(json.dumps(c))))
        c["blocks"][0]["gram"]=[["2"]]
        self.assertFalse(s.replay(1,g,[],f,c))
        self.assertEqual(s.certificate(1,g,[],f,[block([0,1],-1)],[])["status"],"inconclusive")
        with self.assertRaises(ValueError):
            s.certificate(1,g,[],f,[block([0,0])],[])

    def test_ideal_infeasibility(self):
        g=[[t(2,-1)]]
        h=[[t(2),t(0,-1)]]
        f=[t(0,-1)]
        c=s.certificate(1,g,h,f,[block([0])],[[t(0)]])
        self.assertEqual(c["status"],"infeasible")
        self.assertTrue(s.replay(1,g,h,f,c))
        self.assertEqual(s.point(1,g,h,f,[0])["status"],"outside_set")

    def test_search_and_degree_dovetail(self):
        g=[[t(1)],[t(0),t(1,-1)]]
        f=[t(1),t(2,-1)]
        trace=list(s.hierarchy(1,g,[],f))
        self.assertEqual(trace[-1]["degree"],0)
        self.assertTrue(s.replay(1,g,[],f,trace[-1]["certificate"]))
        # First degree cannot express x^2; degree one can.
        trace=list(s.hierarchy(1,[],[],[t(2)]))
        self.assertEqual(trace[0]["certificate"]["status"],"coefficient_identity_impossible")
        self.assertEqual(trace[-1]["degree"],1)
        self.assertEqual(trace[-1]["certificate"]["status"],"nonnegative_on_set")
        self.assertEqual(list(s.monomials(0,3)),[[]])
        self.assertEqual(len(list(s.monomials(2,20))),231)

    def test_gram_free_parameter(self):
        f=[t(0),t(2,4),t(4)]
        template=[{"constraints":[],"monomials":[[0],[1],[2]]}]
        trace=list(s.search(1,[],[],f,template,[]))
        self.assertEqual(trace[0]["status"],"inconclusive")
        self.assertEqual(trace[-1]["status"],"nonnegative_on_set")
        self.assertTrue(s.replay(1,[],[],f,trace[-1]))

    def test_optimization_and_point(self):
        g=[[t(1)]]
        f=[t(0,3),t(1)]
        c=s.optimization_bound(1,g,[],f,3,[block([0])],[],[0])
        self.assertEqual(c["status"],"optimal_value_attained")
        self.assertEqual(unpack(c["gap"]),0)
        self.assertTrue(s.verify_optimization(1,g,[],f,3,[block([0])],[],[0],c))
        w=s.point(1,g,[],[t(1,-1)],[1])
        self.assertEqual(w["status"],"counterexample")
        self.assertTrue(s.verify_point(1,g,[],[t(1,-1)],[1],w))

    def test_coupled_region_budget(self):
        b=[shear()]
        v=shear("1/2")
        g=[[t(0),t(2,-1)],[t(2)]]
        barriers=[{"lambda":0,"proof":proof(block([1],2))},
                  {"lambda":2,"proof":proof()}]
        V=[t(2,3),t(4,-1)]
        P=proof(block([1],2),block([0,1]))
        D=proof(block([0,1],4))
        c=s.region_budget(b,v,1,g,[],barriers,V,P,D)
        self.assertEqual(c["status"],"invariant_region_budget")
        self.assertEqual(unpack(c["reference_integrated_Y0_squared_upper"]),Q(11,8))
        self.assertTrue(s.verify_region(b,v,1,g,[],barriers,V,P,D,c))
        self.assertEqual(s.region_budget(b,shear(),1,g,[],barriers,V,P,D)["status"],"invariant_region_budget")
        self.assertEqual(s.region_budget(b,shear(2),1,g,[],barriers,V,P,D)["status"],"inconclusive")
        self.assertEqual(s.region_budget(b,v,1,g,[],barriers,V,P,proof())["status"],"inconclusive")
        c["reference_integrated_Y0_squared_upper"]=["0","1"]
        self.assertFalse(s.verify_region(b,v,1,g,[],barriers,V,P,D,c))

    def test_large_sparse_degree_and_empty_set(self):
        f=[t(2000)]
        c=s.certificate(1,[],[],f,[block([],1,1000)],[])
        self.assertEqual(c["status"],"nonnegative_on_set")
        self.assertTrue(s.replay(1,[],[],f,c))
        c=s.certificate(0,[],[],[],[],[])
        self.assertEqual(c["status"],"nonnegative_on_set")
        with self.assertRaises(ValueError):
            s.point(1,[],[],f,[1,2])


if __name__=="__main__":
    unittest.main()
