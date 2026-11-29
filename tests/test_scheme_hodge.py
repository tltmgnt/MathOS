import unittest
from mathos.research import scheme_localization as sl, projective_cech as pc
from mathos.research import chow_lefschetz as cl
from mathos.research.analytic_intervals import unpack


class SchemeTests(unittest.TestCase):
    def test_saturation(self):
        I=[[[[1,1],1]]]
        f=[[[1,0],1]]
        c=sl.principal_open(2,I,f)
        self.assertFalse(c["empty_open"])
        self.assertIn([[[0,1],["1","1"]]],c["saturation_basis"])
        self.assertTrue(sl.verify_open(2,I,f,c))
        self.assertFalse(sl.verify_open(2,I,f,dict(c,empty_open=True)))

    def test_empty_open(self):
        self.assertTrue(sl.principal_open(1,[[[[2],1]]],[[[1],1]])["empty_open"])
        self.assertTrue(sl.principal_open(1,[],[])["empty_open"])

    def test_projective_chart(self):
        I=[[[[2,0,0],1],[[0,1,1],-1]]]
        c=sl.projective_chart(2,I,2)
        self.assertFalse(c["empty_chart"])
        self.assertTrue(sl.verify_chart(2,I,2,c))
        with self.assertRaises(ValueError):
            sl.projective_chart(2,[[[[1,0,0],1],[[0,0,0],1]]],0)


class CechTests(unittest.TestCase):
    def test_three_weight_types(self):
        for e,h in (([1,2,0],[1,0,0]),([-1,2,0],[0,0,0]),([-1,-2,-1],[0,0,1])):
            c=pc.monomial(2,sum(e),e)
            self.assertEqual(c["dimensions"],h)
            self.assertTrue(pc.verify_monomial(2,sum(e),e,c))

    def test_line_dimensions(self):
        for k,h in ((4,[15,0,0]),(-1,[0,0,0]),(-2,[0,0,0]),(-3,[0,0,1]),(-6,[0,0,10])):
            c=pc.line_cohomology(2,k)
            self.assertEqual(c["dimensions"],h)
            self.assertTrue(pc.verify_line(2,k,c))


class ChowTests(unittest.TestCase):
    def test_intersection(self):
        a=[[[1,0],1],[[0,1],2]]
        c=cl.intersection([1,1],1,a,1,a)
        self.assertEqual(unpack(c["degree"]),4)
        self.assertTrue(cl.verify_intersection([1,1],1,a,1,a,c))

    def test_primitive(self):
        c=cl.lefschetz([1,1],1,[1,1])
        self.assertEqual(c["primitive_dimension"],1)
        self.assertEqual(unpack(c["signed_primitive_pairing"]["entries"][0][0]),2)
        self.assertTrue(cl.verify_lefschetz([1,1],1,[1,1],c))
        self.assertFalse(cl.verify_lefschetz([1,1],1,[1,1],dict(c,primitive_dimension=0)))

    def test_weighted_lefschetz(self):
        for p in range(3):
            c=cl.lefschetz([2,2],p,[1,3])
            self.assertTrue(c["hard_lefschetz_verified"])
            self.assertTrue(c["hodge_riemann_verified_in_ring_model"])
        with self.assertRaises(ValueError):
            cl.lefschetz([1,1],1,[0,1])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_scheme_hodge"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
