import unittest
from fractions import Fraction as Q
from mathos.research import mixed_tate_filtrations as mt, projective_k0 as k0
from mathos.research import elliptic_periods as ep, cm_elliptic_cycles as cm
from mathos.research.rational_cohomology import matrix
from mathos.research.analytic_intervals import unpack


def mat(rows):
    return matrix(len(rows),len(rows[0]),rows)


def terms(rows):
    return [[m,unpack(c)] for m,c in rows]


class FiltrationTests(unittest.TestCase):
    def test_mixed_tate_flag(self):
        F=[mat([[1],[1]])]+[matrix(2,0,[[],[]])]*3
        c=mt.structure([0,1],F)
        self.assertEqual([x["dimension"] for x in c["graded_pieces"]],[1,1,0,0,0])
        self.assertTrue(mt.verify_structure([0,1],F,c))
        a=mt.morphism([0,1],F,[0,1],F,mat([[1,0],[0,1]]))
        self.assertTrue(a["strict"])
        self.assertTrue(mt.verify_morphism([0,1],F,[0,1],F,mat([[1,0],[0,1]]),a))

    def test_invalid_purity_and_map(self):
        Z=matrix(2,0,[[],[]])
        with self.assertRaises(ValueError):
            mt.structure([0,1],[mat([[1],[0]]),Z,Z,Z])
        F=[mat([[1],[1]]),Z,Z,Z]
        with self.assertRaises(ValueError):
            mt.morphism([0,1],F,[0,1],F,mat([[1,0],[0,0]]))


class KTheoryTests(unittest.TestCase):
    def test_negative_line(self):
        a=k0.line([2],[-3])
        c=k0.riemann_roch([2],terms(a["class"]))
        self.assertEqual(c["euler_characteristic"],1)
        self.assertTrue(k0.verify_riemann_roch([2],terms(a["class"]),c))
        self.assertFalse(k0.verify_riemann_roch([2],terms(a["class"]),dict(c,euler_characteristic=2)))

    def test_product_and_tensor(self):
        a=k0.line([1,2],[2,3])
        b=k0.line([1,2],[-1,1])
        c=k0.tensor([1,2],terms(a["class"]),terms(b["class"]))
        self.assertEqual(c["product"],k0.line([1,2],[1,4])["class"])
        self.assertEqual(k0.riemann_roch([1,2],terms(c["product"]))["euler_characteristic"],30)
        self.assertTrue(k0.verify_tensor([1,2],terms(a["class"]),terms(b["class"]),c))

    def test_virtual_class_and_nilpotent(self):
        self.assertEqual(k0.riemann_roch([1],[[[1],-2]])["euler_characteristic"],-2)
        self.assertEqual(k0.tensor([1],[[[1],1]],[[[1],1]])["product"],[])
        with self.assertRaises(ValueError):
            k0.riemann_roch([1],[[[0],"1/2"]])


class PeriodCycleTests(unittest.TestCase):
    def test_square_period(self):
        c=ep.comparison(1,8,48)
        a,b=map(unpack,c["real_period"])
        self.assertGreater(a,Q(262,100))
        self.assertLess(b,Q(263,100))
        l,u=map(unpack,c["determinant_imaginary_interval"])
        self.assertGreater(l,Q(628,100))
        self.assertLess(u,Q(629,100))
        self.assertTrue(c["invertibility_certified"])
        self.assertTrue(ep.verify_comparison(1,8,48,c))

    def test_hodge_dimensions(self):
        for p,h in enumerate([1,9,9,1]):
            c=cm.realize(1,3,p)
            self.assertEqual(c["hodge_dimension"],h)
            self.assertEqual(c["cycle_span_dimension"],h)

    def test_explicit_cm_divisor(self):
        # basis 01,02,03,12,13,23; pullback of point by z0+i*z1
        v=[1,1,0,0,1,1]
        c=cm.realize(5,2,1,v)
        self.assertEqual(c["hodge_dimension"],4)
        self.assertIsNotNone(c["input_cycle_coordinates"])
        self.assertTrue(cm.verify_realization(5,2,1,v,c))
        self.assertFalse(cm.verify_realization(5,2,1,v,dict(c,cycle_span_dimension=3)))
        with self.assertRaises(ValueError):
            cm.realize(5,2,1,[0,1,0,0,0,0])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_hodge_periods"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
