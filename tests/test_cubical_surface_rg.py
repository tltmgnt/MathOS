import unittest
from fractions import Fraction as Q
from itertools import product
from mathos.research.analytic_intervals import unpack
from mathos.research import su2_surface_cluster_rg as s
from mathos.research import su2_shared_link_rg as h
from mathos.research import su2_planar_blocking as g

ONE=(1,0,0,0)
I=(0,1,0,0)
J=(0,0,1,0)
K=(0,0,0,1)


def retained(shape, targets):
    targets={(tuple(v),i) for v,i in targets}
    return [(v,i,ONE) for v in product(*(range(n+1) for n in shape))
            for i in range(len(shape)) if v[i]<shape[i] and (v,i) not in targets]


class SurfaceTests(unittest.TestCase):
    def test_dimension_and_cap(self):
        c=s.criterion(4,"1/3000")
        self.assertEqual(c["plaquettes_per_link_upper"],6)
        self.assertEqual(c["plaquette_adjacency_degree_upper"],20)
        cap=unpack(c["uniform_rate_cap"])
        self.assertTrue(s.criterion(4,cap)["kp"]["kp_condition_holds"])
        self.assertFalse(s.criterion(4,cap*2)["kp"]["kp_condition_holds"])
        self.assertTrue(s.verify_criterion(4,"1/3000",2,4,c))

    def test_pressure_tail(self):
        a=s.criterion(3,"1/2000",2,4)
        b=s.criterion(3,"1/2000",2,8)
        self.assertEqual(unpack(a["pressure_tail_per_plaquette_upper"]),
                         16*unpack(b["pressure_tail_per_plaquette_upper"]))

    def test_rectangle(self):
        a=s.rectangle_bound(4,"1/10000",[2,2])
        b=s.rectangle_bound(4,"1/10000",[4,4])
        self.assertLess(unpack(b["absolute_normalized_wilson_expectation_upper"]),
                        unpack(a["absolute_normalized_wilson_expectation_upper"]))
        self.assertTrue(s.verify_rectangle(4,"1/10000",[2,2],2,48,a))
        self.assertFalse(a["physical_mass_gap_certified"])
        self.assertEqual(unpack(s.rectangle_bound(3,0,[1,1])["absolute_normalized_wilson_expectation_upper"]),0)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            s.rectangle_bound(4,"1/2",[1,1])
        with self.assertRaises(ValueError):
            s.criterion(5,0)


class HaarTests(unittest.TestCase):
    def test_pair(self):
        c=h.eliminate([ONE,ONE],["1/2","1/2"])
        self.assertEqual(unpack(c["effective_weight"]),Q(17,16))
        self.assertEqual(unpack(c["pair_contribution"]),Q(1,16))
        self.assertEqual(unpack(h.eliminate([ONE,I],["1/2"]*2)["effective_weight"]),1)
        self.assertTrue(h.verify_eliminate([ONE,ONE],["1/2"]*2,c))

    def test_four_and_six(self):
        c=h.eliminate([ONE]*6,["1/2"]*6)
        terms={k:unpack(v) for k,v in c["orders"]}
        self.assertEqual(terms[2],Q(15,16))
        self.assertEqual(terms[4],Q(15,128))
        self.assertEqual(terms[6],Q(5,4096))
        self.assertIsNone(c["pair_action_approximation_error_upper"])

    def test_gauge_invariance(self):
        a=[ONE,I,J,K]
        t=["1/4"]*4
        b=[g._mul(g._mul(I,x),g._inv(J)) for x in a]
        self.assertEqual(h.eliminate(a,t),h.eliminate(b,t))

    def test_action_bound(self):
        c=h.eliminate([ONE]*4,["1/8"]*4)
        self.assertGreater(unpack(c["pair_action_approximation_error_upper"]),
                           unpack(c["higher_order_weight_remainder_upper"]))
        self.assertFalse(h.verify_eliminate([ONE]*4,["1/8"]*4,dict(c,effective_weight=["1","1"])))

    def test_four_dimensional_star(self):
        shape=[1,2,2,2]
        target=[((0,1,1,1),0)]
        c=h.cubical_batch(shape,retained(shape,target),target,"1/8")
        self.assertEqual(c["stars"][0]["certificate"]["incident_faces"],6)
        self.assertEqual(c["effective_factor"],h.eliminate([ONE]*6,["1/8"]*6)["effective_weight"])
        self.assertTrue(h.verify_batch(shape,retained(shape,target),target,"1/8",c))

    def test_disjoint_batch(self):
        shape=[1,3]
        targets=[((0,0),0),((0,3),0)]
        c=h.cubical_batch(shape,retained(shape,targets),targets,"1/2")
        self.assertEqual(unpack(c["effective_factor"]),1)
        targets=[((0,0),0),((0,1),0)]
        with self.assertRaises(ValueError):
            h.cubical_batch(shape,retained(shape,targets),targets,"1/2")

    def test_cube(self):
        links=[(v,i,[ONE,I,J,K][(v+i)%4]) for v in range(8)
               for i in range(3) if not v&(1<<i)]
        c=h.cube_identity(links)
        self.assertEqual(c["ordered_products"],[c["body_diagonal_path_ratio"]]*2)
        self.assertTrue(h.verify_cube(links,c))
        with self.assertRaises(ValueError):
            h.cube_identity(links[:-1])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_cubical_surface_rg"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
