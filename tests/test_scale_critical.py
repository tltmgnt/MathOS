import unittest
from fractions import Fraction
from mathos.research import critical_fourier as cf
from mathos.research import ns_critical_space as cs
from mathos.research import ns_frequency_regularity as fr
from mathos.research.analytic_intervals import unpack


def shear(k=1,a=1,j=0):
    return [{"k":[s*k,0,0],"j":j,"u":[[0,0],[a,0],[0,0]]} for s in (-1,1)]


def cross(k=1,a=1):
    return [{"k":[0,s*k,0],"j":0,"u":[[a,0],[0,0],[0,0]]} for s in (-1,1)]


class FourierTests(unittest.TestCase):
    def test_fractional_norm(self):
        u=shear(1)+shear(8,2)
        c=cf.spectrum(u,16)
        self.assertEqual([unpack(x) for x in c["homogeneous_h_half_squared"]],[66,66])
        self.assertEqual(unpack(c["besov_b_half_2_infinity_squared"]),64)
        self.assertTrue(cf.verify_spectrum(u,16,c))
        self.assertFalse(cf.verify_spectrum(u,16,dict(c,dyadic_h_half_squared=["0","1"])))

    def test_irrational_enclosure(self):
        u=[{"k":[s,s,s],"j":0,"u":[[1,0],[-1,0],[0,0]]} for s in (-1,1)]
        for bits in (0,16,128):
            c=cf.spectrum(u,bits)
            a,b=map(unpack,c["homogeneous_h_half_squared"])
            self.assertLessEqual(a*a,48)
            self.assertGreaterEqual(b*b,48)
            self.assertTrue(cf.verify_spectrum(u,bits,c))
        with self.assertRaises(ValueError):
            cf.spectrum(u,257)

    def test_tail_and_large_frequency(self):
        u=shear(1)+shear(10**50,2)
        c=cf.tail(u,1)
        self.assertEqual(unpack(c["fraction"]),Fraction(4,5))
        self.assertTrue(cf.verify_tail(u,1,c))
        self.assertEqual(unpack(cf.tail([],0)["fraction"]),0)

    def test_shell_interaction_and_commutator(self):
        a,b=shear(),cross(8)
        c=cf.interactions(a,b)
        self.assertTrue(c["parts"]["low_high"])
        self.assertEqual(c["parts"]["low_high"],c["full"])
        self.assertTrue(cf.verify_interactions(a,b,c))
        # output frequencies (1,8,0) retain shell 3, so choose an input
        # whose frequency crosses a sharp boundary.
        a,b=shear(8),cross()
        w=cf.commutator(a,b,3)
        self.assertTrue(w["commutator"])
        self.assertLessEqual(unpack(w["l1"]),unpack(w["pair_bound"]))
        self.assertTrue(cf.verify_commutator(a,b,3,w))
        self.assertFalse(cf.verify_commutator(a,b,3,dict(w,commutator=[])))


class CriticalTests(unittest.TestCase):
    def test_small_data_high_frequency(self):
        u=shear(1000,1)
        c=cs.small_data(u,1,"1/20")
        self.assertEqual(unpack(c["bound"]["initial_norm_bound"]),Fraction(1,500))
        self.assertEqual(c["bound"]["status"],"global_critical_mild_solution")
        self.assertTrue(cs.verify_small_data(u,1,"1/20",c))
        self.assertEqual(cs.small_data(shear(),1,"1/20")["bound"]["status"],"inconclusive")
        self.assertEqual(cs.bound(0,1,"1/12")["status"],"inconclusive")

    def test_product(self):
        c=cs.product(shear(3),cross(5))
        self.assertTrue(c["nonlinearity"])
        self.assertTrue(cs.verify_product(shear(3),cross(5),c))
        self.assertLessEqual(unpack(c["x_minus_one"]),unpack(c["product_upper"]))
        with self.assertRaises(ValueError):
            cs.small_data([{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}],1,1)

    def test_invalid_field(self):
        with self.assertRaises(ValueError):
            cf.spectrum(shear()[:1])
        with self.assertRaises(ValueError):
            cs.product(shear(j=1),cross())


class FrequencyTests(unittest.TestCase):
    def test_vorticity(self):
        c=fr.vorticity_bound(shear(7,2),1)
        self.assertEqual(unpack(c["vorticity_wiener_integral_majorant"]),28)
        self.assertFalse(c["actual_solution_bound"])
        self.assertTrue(fr.verify_vorticity(shear(7,2),1,c))
        w=fr.continuation(2,10**50)
        self.assertEqual(w["dyadic_exponent"],12*10**50)
        self.assertTrue(fr.verify_continuation(2,10**50,w))
        self.assertFalse(fr.verify_continuation(2,10**50,dict(w,actual_solution_integral_verified=True)))

    def test_shell_energy(self):
        u=shear(2)
        c=fr.shell_energy(u,1,1,1)
        self.assertEqual(unpack(c["dissipation"]),8)
        self.assertEqual(unpack(c["residual_work"]),8)
        self.assertTrue(fr.verify_shell(u,1,1,1,c))
        self.assertFalse(fr.verify_shell(u,1,1,1,dict(c,residual_work=["0","1"])))
        for s in (-1,0,1,2):
            v=shear(1)+cross(4)+shear(2,2,1)
            self.assertTrue(fr.verify_shell(v,1,1,s,fr.shell_energy(v,1,1,s)))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        r=tg.infrastructure_report()
        self.assertEqual(r["canonical_claim_promotions"],0)
        self.assertEqual(r["joint"]["status"],"BLOCKED")
        self.assertEqual(set(r["scoped_scale_critical"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
