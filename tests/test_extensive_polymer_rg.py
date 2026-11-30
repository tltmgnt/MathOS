import unittest
from fractions import Fraction as Q
from itertools import product
from mathos.research.analytic_intervals import unpack, Grid
from mathos.research import extensive_polymer_rg as p
from mathos.research import exact_chain_rg as c
from mathos.research import su2_planar_blocking as g


class PolymerTests(unittest.TestCase):
    def test_uniform_criterion(self):
        self.assertTrue(p.uniform_criterion(4,"1/200")["kp_condition_holds"])
        self.assertFalse(p.uniform_criterion(4,"1/10")["kp_condition_holds"])

    def test_volume_independent(self):
        for n in (4,40,400):
            x=p.criterion(n,[(i,i+1) for i in range(n-1)],
                          [([i],"1/100") for i in range(n)])
            self.assertTrue(x["kp_condition_holds"])
            self.assertEqual(unpack(x["anchored_marked_norm"]),Q(3,50))
            self.assertEqual(unpack(x["pressure_log_tail_upper"]),Q(3,1600))

    def test_partition(self):
        args=(3,[(0,1),(1,2)],
              [([0],"1/100"),([1],"-1/100"),([2],"1/100"),([0,1],"1/1000")],2,6)
        x=p.replay(*args)
        self.assertEqual(unpack(x["partition"]),Q(10111,10000))
        self.assertTrue(x["criterion"]["kp_condition_holds"])
        self.assertTrue(p.verify_replay(*args,x))
        self.assertFalse(p.verify_replay(*args,dict(x,partition=["0","1"])))

    def test_log_tail(self):
        x=p.replay(1,[],[([0],"1/100")],2,5)
        z=Q(1,100)
        partial=sum((-1)**(k+1)*z**k/k for k in range(1,6))
        self.assertEqual(unpack(x["log_partial_sum"]),partial)
        self.assertLessEqual(z**6/6,unpack(x["criterion"]["log_partition_tail_upper"]))

    def test_disconnected_rejected(self):
        with self.assertRaises(ValueError):
            p.criterion(3,[(0,1)],[([0,2],"1/100")])

    def test_failed_kp(self):
        x=p.replay(1,[],[([0],-1)],2,4)
        self.assertFalse(x["criterion"]["kp_condition_holds"])
        self.assertIsNone(x["criterion"]["log_partition_tail_upper"])


class ChainTests(unittest.TestCase):
    def test_exact_marginal(self):
        t=[Q(1,3),Q(-1,4),Q(1,5),Q(1,2)]
        x=c.chain_flow(t,2)
        coarse=list(map(unpack,x["stages"][0]["bonds"]))
        for a,b,d in product((-1,1),repeat=3):
            actual=sum((1+t[0]*a*y)*(1+t[1]*y*b)*
                       (1+t[2]*b*z)*(1+t[3]*z*d)
                       for y,z in product((-1,1),repeat=2))/4
            self.assertEqual(actual,(1+coarse[0]*a*b)*(1+coarse[1]*b*d))
        self.assertEqual(unpack(x["stages"][-1]["bonds"][0]),Q(-1,120))
        self.assertTrue(c.verify_chain(t,2,2,x))

    def test_extensive_contraction(self):
        x=c.chain_flow(["1/2"]*128,7)
        self.assertEqual(unpack(x["stages"][-1]["max_bond"]),Q(1,2)**128)
        self.assertEqual(unpack(x["initial_anchored_edge_norm"]),4)

    def test_field_regulator(self):
        a=c.field_regulator(1,4,"1/8",3)
        b=c.field_regulator(1,4,"1/8",5)
        self.assertEqual(unpack(a["tail_exponent"]),Q(-7,2))
        self.assertLess(unpack(b["coordinate_tail_upper"]),unpack(a["coordinate_tail_upper"]))

    def test_invalid_depth(self):
        with self.assertRaises(ValueError):
            c.chain_flow(["1/2"]*3,1)


class GaugeTests(unittest.TestCase):
    def test_path(self):
        I=(0,1,0,0)
        J=(0,0,1,0)
        K=(0,0,0,1)
        one=(1,0,0,0)
        links=[(0,1,I),(1,2,J),(2,0,K)]
        gauges=[(0,J),(1,K),(2,I)]
        x=g.path_transport(links,[0,1,2],gauges)
        self.assertEqual(list(map(unpack,x["coarse_link"])),list(K))
        self.assertEqual(x["transformed_coarse_link"],x["endpoint_transformation"])
        self.assertTrue(g.path_transport(links,[0,1,2,0],gauges)["closed_loop_trace_preserved"])
        self.assertEqual(list(map(unpack,g.path_transport(links,[0,1,0],gauges)["coarse_link"])),list(one))

    def test_character_convolution(self):
        a=[[(1,"1/4"),(2,"1/8")]]*4
        x=g.strip_flow(a,2)
        self.assertEqual(unpack(x["stages"][0]["plaquette_densities"][0][0][1]),Q(1,64))
        self.assertEqual(unpack(x["stages"][1]["plaquette_densities"][0][0][1]),Q(1,16384))
        self.assertTrue(g.verify_strip(a,2,1,x))

    def test_character_orthogonality(self):
        x=g.strip_flow([[(1,"1/4")],[(2,"1/4")]],1)
        self.assertEqual(x["stages"][0]["plaquette_densities"],[[]])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            g.path_transport([(0,1,(1,1,0,0))],[0,1],[])
        with self.assertRaises(ValueError):
            g.strip_flow([[(1,1)],[]],1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        x=tg.infrastructure_report()
        self.assertEqual(x["canonical_claim_promotions"],0)
        self.assertEqual(x["joint"]["status"],"BLOCKED")
        self.assertEqual(set(x["scoped_extensive_polymer_rg"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
