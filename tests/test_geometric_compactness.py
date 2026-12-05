import itertools
import unittest
from fractions import Fraction

from mathos.research import gh_correspondence as gh
from mathos.research import flat_metric_compactness as fm
from mathos.research import singularity_models as sm
from mathos.research.analytic_intervals import unpack


class GHTests(unittest.TestCase):
    def test_point_collapse_and_diameter(self):
        a=[[0,2],[2,0]]
        b=[[0]]
        r=[[0,0],[1,0]]
        c=gh.bounds(a,b,r,[0,1])
        self.assertTrue(c["exact"])
        self.assertEqual(unpack(c["upper"]),1)
        self.assertTrue(gh.verify_bounds(a,b,r,[0,1],None,c))
        c["upper"]=["0","1"]
        self.assertFalse(gh.verify_bounds(a,b,r,[0,1],None,c))

    def test_packing_not_only_diameter(self):
        a=[[int(i!=j) for j in range(3)] for i in range(3)]
        b=[[0,1],[1,0]]
        c=gh.bounds(a,b,[[0,0],[1,0],[2,1]],[0,1,2])
        self.assertTrue(c["exact"])
        self.assertEqual(unpack(c["lower"]),Fraction(1,2))

    def test_composition(self):
        a,b,c=([[0,k],[k,0]] for k in (2,3,5))
        r=[[0,0],[1,1]]
        w=gh.compose(a,b,c,r,r)
        self.assertEqual(unpack(w["composite"]["upper"]),Fraction(3,2))
        self.assertTrue(gh.verify_composition(a,b,c,r,r,w))

    def test_reject_invalid_relations_and_metrics(self):
        a=[[0,1],[1,0]]
        for r in ([[0,0]],[[0,0],[0,0],[1,1]],[[True,0],[0,1]]):
            with self.assertRaises(ValueError):
                gh.bounds(a,a,r)
        with self.assertRaises(ValueError):
            gh.bounds([[0,1,3],[1,0,1],[3,1,0]],[[0]],[[0,0],[1,0],[2,0]])
        with self.assertRaises(ValueError):
            gh.bounds(a,a,[[0,0],[1,1]],[0,1])


class FlatMetricTests(unittest.TestCase):
    def test_geodesics_and_independent_lattice_oracle(self):
        for a,b in itertools.product(range(-3,4),repeat=2):
            c=fm.geodesic([2,3],[0,0],[a,b])
            brute=min((a-2*i)**2+(b-3*j)**2 for i,j in itertools.product(range(-4,5),repeat=2))
            self.assertEqual(unpack(c["distance_squared"]),brute)
            self.assertTrue(fm.verify_geodesic([2,3],[0,0],[a,b],c))
        c=fm.geodesic([2,3],[0,0],[1,0])
        self.assertTrue(c["multiple_minimizers"])
        self.assertEqual(unpack(c["injectivity_radius"]),1)
        self.assertFalse(fm.verify_geodesic([2,3],[0,0],[1,0],dict(c,multiple_minimizers=False)))

    def test_collapse_and_large_grid(self):
        c=fm.compare([2,"1/1000"],[2,0])
        self.assertEqual(c["dimensions"],[2,1])
        self.assertEqual(unpack(c["gh_upper"]),Fraction(1,4000))
        self.assertTrue(fm.verify_compare([2,"1/1000"],[2,0],c))
        w=fm.grid([1,2,3],Fraction(1,10**60))
        self.assertGreater(w["center_count"],10**180)
        self.assertTrue(fm.verify_grid([1,2,3],Fraction(1,10**60),w))
        with self.assertRaises(ValueError):
            fm.geodesic([0],[0],[0])

    def test_family_net(self):
        c=fm.family_net(3,5,"1/10")
        for p in ([0,0,0],[5,5,5],["1/3","2/7","4/3"]):
            w=fm.locate(3,5,"1/10",p,c)
            self.assertTrue(fm.verify_location(3,5,"1/10",p,c,w))
            self.assertLessEqual(unpack(w["comparison"]["gh_upper"]),unpack(c["gh_radius"]))
        with self.assertRaises(ValueError):
            fm.locate(3,5,"1/10",[1,1,6],c)
        self.assertEqual(fm.family_net(10,0,1)["center_count"],1)


class SingularityTests(unittest.TestCase):
    def test_product_type_I(self):
        f=[{"kind":"sphere","dimension":3,"scale":4},
           {"kind":"sphere","dimension":2,"scale":4},
           {"kind":"torus","dimension":2,"scale":1}]
        for t in (0,"1/2","999/1000"):
            c=sm.ricci_rescaling(f,t)
            self.assertTrue(sm.verify_ricci(f,t,c))
            self.assertEqual(unpack(c["rescaled_factors"][0]["rescaled_scale"]),4)
            self.assertEqual(unpack(c["rescaled_factors"][0]["rescaled_sectional"]),Fraction(1,4))
            self.assertLessEqual(unpack(c["scaled_curvature_norm_squared"]),unpack(c["type_I_squared_constant"]))
            self.assertFalse(c["rescaled_factors"][1]["shrinks_at_first_extinction"])
        with self.assertRaises(ValueError):
            sm.ricci_rescaling(f,1)
        with self.assertRaises(ValueError):
            sm.ricci_rescaling(f[-1:],0)

    def test_dimension_four_scaling(self):
        for d in (2,3,4,5,6):
            c=sm.gauge_concentration(d,"1/10",2)
            self.assertEqual(unpack(c["energy"]),unpack(c["base_energy"])*Fraction(1,10)**(d-4))
            self.assertEqual(unpack(c["base_bump_squared_integral"]),Fraction(256,315))
            self.assertEqual(unpack(c["base_derivative_squared_integral"]),Fraction(256,105))
            self.assertTrue(sm.verify_gauge(d,"1/10",2,c))
        c=sm.gauge_concentration(4,"1/1000",2)
        self.assertEqual(c["energy"],c["base_energy"])
        self.assertFalse(sm.verify_gauge(4,"1/1000",2,dict(c,energy=["0","1"])))

    def test_concentration_modulus(self):
        for L in (0,1,10**10):
            c=sm.critical_modulus("1/1000",L)
            self.assertLess(unpack(c["witness"]["same_mass_dirac_test_error"]),Fraction(1,1000))
            self.assertTrue(sm.verify_modulus("1/1000",L,c))
        with self.assertRaises(ValueError):
            sm.critical_modulus(0,1)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_geometric_compactness"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
