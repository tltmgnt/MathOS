import unittest
from fractions import Fraction as Q
from mathos.research import compact_heat_kernel as hk
from mathos.research import planar_heat_gauge as pg
from mathos.research import running_coupling as rg
from mathos.research.analytic_intervals import unpack


class HeatTests(unittest.TestCase):
    def test_casimir(self):
        for n,k,c,d in ((2,1,Q(3,4),2),(2,2,2,3),(3,[1,0],Q(4,3),3),
                        (3,[0,1],Q(4,3),3),(3,[1,1],3,8)):
            w=hk.sector(n,k,1,32)
            self.assertEqual(unpack(w["casimir"]),c)
            self.assertEqual(w["dimension"],d)
            self.assertTrue(hk.verify_sector(n,k,1,32,w))
            self.assertFalse(hk.verify_sector(n,k,1,32,dict(w,multiplicity=0)))

    def test_trace(self):
        for n in (2,3):
            a=hk.trace(n,2,8,64)
            b=hk.trace(n,2,12,64)
            self.assertEqual(a["status"],"enclosed")
            self.assertLess(unpack(b["tail_upper"]),unpack(a["tail_upper"]))
            l,h=map(unpack,a["trace_interval"])
            L,H=map(unpack,b["trace_interval"])
            self.assertLessEqual(max(l,L),min(h,H))
            self.assertGreater(l,1)
            self.assertTrue(hk.verify_trace(n,2,8,64,a))
        self.assertEqual(hk.trace(2,"1/1000",1)["status"],"inconclusive")

    def test_semigroup(self):
        c=hk.semigroup(3,[1,1],["1/3","1/7",2],64)
        self.assertEqual(unpack(c["total_time"]),Q(52,21))
        self.assertTrue(hk.verify_semigroup(3,[1,1],["1/3","1/7",2],64,c))
        with self.assertRaises(ValueError):
            hk.semigroup(3,[1,1],[0])

    def test_concentration(self):
        c=hk.concentration(2,"1/100","1/10")
        self.assertEqual(unpack(c["probability_upper"]),Q(3,40))
        self.assertTrue(hk.verify_concentration(2,"1/100","1/10",c))
        with self.assertRaises(ValueError):
            hk.sector(3,[1,-1],1)


class PlanarTests(unittest.TestCase):
    def test_refinement(self):
        for n,k in ((2,1),(3,[1,0])):
            c=pg.refinement(n,k,2,"1/4",4,10,48)
            self.assertEqual(c["coarse"]["wilson_interval"],c["fine"]["wilson_interval"])
            self.assertEqual(unpack(c["fine"]["cell_area"]),Q(1,400))
            self.assertTrue(pg.verify_refinement(n,k,2,"1/4",4,10,48,c))

    def test_universality(self):
        args=(2,2,1,"1/100",100,"49/50",2,64)
        c=pg.universality(*args)
        self.assertTrue(c["local_interval_test_passed"])
        self.assertEqual(unpack(c["global_error_upper"]),Q(1,50))
        self.assertFalse(c["law_existence_verified"])
        self.assertTrue(pg.verify_universality(*args,c))
        self.assertFalse(pg.verify_universality(*args,dict(c,law_existence_verified=True)))
        self.assertFalse(pg.universality(2,2,1,"1/100",100,"1/2",2)["local_interval_test_passed"])

    def test_gap(self):
        for h in (1,"1/1000"):
            c=pg.physical_gap(3,3,h)
            self.assertEqual(unpack(c["gap"]),4)
            self.assertEqual(c["first_excited_multiplicity"],18)
            self.assertTrue(pg.verify_gap(3,3,h,c))
            self.assertFalse(c["physical_4d_gauge_gap_certified"])


class RunningTests(unittest.TestCase):
    def test_flow(self):
        c=rg.flow(2,3,1)
        self.assertEqual(unpack(c["final_squared_coupling"]),Q(2,7))
        self.assertTrue(rg.verify_flow(2,3,1,c))
        with self.assertRaises(ValueError):
            rg.flow(2,3,"-1/6")

    def test_composition(self):
        c=rg.compose(2,3,[1,"-1/2",2])
        self.assertEqual(unpack(c["combined"]["final_squared_coupling"]),Q(1,8))
        self.assertTrue(rg.verify_composition(2,3,[1,"-1/2",2],c))
        with self.assertRaises(ValueError):
            rg.compose(2,3,[-1,2])

    def test_uv_modulus(self):
        c=rg.ultraviolet_modulus(2,3,"1/100000")
        self.assertLess(unpack(c["flow"]["final_squared_coupling"]),Q(1,100000))
        self.assertTrue(rg.verify_modulus(2,3,"1/100000",c))
        self.assertFalse(c["actual_gauge_beta_verified"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_weak_coupling"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
