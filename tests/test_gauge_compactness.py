import unittest
from fractions import Fraction as Q
from mathos.research import abelian_coulomb as ac, flat_su2_moduli as sm
from mathos.research import instanton_gauge_limits as ig
from mathos.research.analytic_intervals import unpack


class CoulombTests(unittest.TestCase):
    def test_projection_winding_and_curvature(self):
        h=["3/2","-3/4"]
        rows=[[[1,0],[3,2],[4,5]]]
        c=ac.coulomb(h,rows)
        self.assertEqual(list(map(unpack,c["harmonic"])),[Q(-1,2),Q(1,4)])
        self.assertEqual(c["gauge_winding"],[2,-1])
        self.assertEqual(unpack(c["curvature_l2_squared"]),Q(29,2))
        self.assertEqual(unpack(c["connection_l2_squared"]),Q(237,16))
        self.assertTrue(ac.verify_coulomb(h,rows,c))
        self.assertFalse(ac.verify_coulomb(h,rows,dict(c,gauge_winding=[1,-1])))

    def test_orbit_and_tail(self):
        h=[0,0]
        A=[[[3,0],[0,2],[0,0]]]
        B=[[[3,0],[9,2],[3,0]]]
        c=ac.compactness(h,A,[1,-2],B,2,18)
        self.assertTrue(c["same_gauge_orbit"])
        d=ac.compactness(h,A,h,[],2,18)
        self.assertEqual(unpack(d["actual_high_mode_difference_squared"]),2)
        self.assertEqual(unpack(d["low_mode_difference_squared"]),0)
        self.assertEqual(unpack(d["uniform_high_mode_difference_squared_upper"]),18)
        self.assertTrue(ac.verify_compactness(h,A,h,[],2,18,d))
        with self.assertRaises(ValueError):
            ac.compactness(h,A,h,[],2,17)

    def test_duplicate_and_invalid_frequency(self):
        c=ac.coulomb([0,0],[[[1,0],[0,2],[0,3]],[[-1,0],[0,-2],[0,3]]])
        self.assertEqual(c["transverse_modes"],[])
        with self.assertRaises(ValueError):
            ac.coulomb([0,0],[[[0,0],[1,0],[0,0]]])


class ModuliTests(unittest.TestCase):
    def test_conjugacy_and_orientation(self):
        A=[["3/5","4/5",0,0],[0,1,0,0]]
        B=[["3/5",0,"4/5",0],[0,0,1,0]]
        c=sm.orbit(A,B)
        self.assertTrue(c["equivalent"])
        self.assertTrue(sm.verify_orbit(A,B,c))
        self.assertFalse(sm.orbit(A,[B[0],[0,0,-1,0]])["equivalent"])
        self.assertFalse(sm.verify_orbit(A,B,dict(c,equivalent=False)))

    def test_deformation_strata(self):
        A=[["3/5","4/5",0,0],[1,0,0,0]]
        c=sm.deformation(A)
        self.assertEqual([x["betti"] for x in c["cohomology"]["degrees"]],[1,2,1])
        self.assertEqual(unpack(c["positive_cellular_eigenvalue"]),Q(64,25))
        self.assertTrue(sm.verify_deformation(A,c))
        d=sm.deformation([[1,0,0,0],[-1,0,0,0]])
        self.assertEqual([x["betti"] for x in d["cohomology"]["degrees"]],[3,6,3])
        self.assertIsNone(d["positive_cellular_eigenvalue"])
        self.assertTrue(d["central_stratum"])

    def test_reject_nonflat(self):
        with self.assertRaises(ValueError):
            sm.deformation([[0,1,0,0],[0,0,1,0]])
        with self.assertRaises(ValueError):
            sm.deformation([[2,0,0,0],[1,0,0,0]])


class InstantonTests(unittest.TestCase):
    def test_punctured_transition(self):
        x=[1,-2,"1/2",3]
        c=ig.transition("3/2",x)
        self.assertEqual(unpack(c["curvature_norm_squared"]),96*Q(3,2)**4/Q(33,2)**4)
        self.assertTrue(c["coulomb_on_punctured_space"])
        self.assertTrue(ig.verify_transition("3/2",x,c))
        self.assertFalse(ig.verify_transition("3/2",x,dict(c,global_smooth_gauge=True)))
        with self.assertRaises(ValueError):
            ig.transition(1,[0,0,0,0])

    def test_one_bubble_and_rescaling(self):
        x=["1/100",0,0,0]
        y=[0,0,0,0]
        c=ig.defect("1/100",x,y,1)
        self.assertEqual(unpack(c["normalized_energy_wasserstein_one_upper"]),Q(3,100))
        self.assertLess(unpack(c["outside_energy_fraction_upper"]),Q(1,100000))
        self.assertEqual(unpack(c["defect_atom_energy_over_8pi_squared"]),1)
        self.assertTrue(ig.verify_defect("1/100",x,y,1,c))
        d=ig.rescale("1/100",x,[1,2,3,4])
        self.assertTrue(d["exact_rescaling"])
        self.assertTrue(ig.verify_rescale("1/100",x,[1,2,3,4],d))
        with self.assertRaises(ValueError):
            ig.defect(1,x,y,"1/100")

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_gauge_compactness"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
