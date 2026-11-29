import unittest
from fractions import Fraction as Q
from mathos.research import complex_monge_ampere as ma, separable_calabi_yau as sc
from mathos.research import monge_ampere_stability as ms
from mathos.research.analytic_intervals import unpack


def coeffs(rows):
    return {tuple(k):unpack(v) for k,v in rows}


class DeterminantTests(unittest.TestCase):
    def test_coupled_rank_one(self):
        m=[1,2]
        P=[[[1,1],1]]
        c=ma.certificate(m,P)
        self.assertEqual(unpack(c["normalized_metric_perturbation_bound"]),Q(3,8))
        self.assertEqual(coeffs(c["normalized_density"]),{(0,0):1,(1,1):Q(-3,16),(-1,-1):Q(-3,16)})
        self.assertTrue(ma.verify_certificate(m,P,1,c))
        self.assertFalse(ma.verify_certificate(m,P,1,dict(c,globally_positive=False)))

    def test_coupled_nonlinear(self):
        P=[[[1,0],1],[[1,1],"1/2"]]
        c=ma.certificate([1,1],P)
        self.assertEqual(coeffs(c["normalized_density"])[(2,1)],Q(1,128))
        self.assertEqual(unpack(c["normalized_total_volume"]),1)
        self.assertEqual(unpack(c["normalized_metric_perturbation_bound"]),Q(1,2))

    def test_linearization(self):
        P=[[[1,0],1]]
        V=[[[0,1],1]]
        c=ma.linearization([1,1],P,V)
        d=coeffs(c["normalized_density_derivative"])
        self.assertEqual(d[(0,1)],Q(-1,8))
        self.assertEqual(d[(1,1)],Q(1,64))
        self.assertNotIn((0,0),d)
        self.assertTrue(ma.verify_linearization([1,1],P,V,1,c))

    def test_reject_unsafe(self):
        with self.assertRaises(ValueError):
            ma.certificate([1],[[[1],4]])
        with self.assertRaises(ValueError):
            ma.certificate([1],[[[0],1]])
        with self.assertRaises(ValueError):
            ma.certificate([1],[[[1],1]],"3/2")


class SeparableTests(unittest.TestCase):
    def test_exact_path(self):
        c=sc.solve([1,2],[1,2],["3/4","-3/4"],1)
        self.assertEqual(list(map(unpack,c["relative_metric_bounds"])),[Q(1,4),Q(7,4)])
        self.assertEqual(coeffs(c["prescribed_density"])[(1,2)],Q(-9,64))
        self.assertTrue(sc.verify_solution([1,2],[1,2],["3/4","-3/4"],1,c))
        self.assertFalse(c["general_continuity_method_proved"])
        z=sc.solve([1,2],[1,2],["3/4","-3/4"],0)
        self.assertEqual(coeffs(z["prescribed_density"]),{(0,0):1})

    def test_ricci(self):
        c=sc.ricci([2],[2],["1/2"],1,[1])
        self.assertEqual(unpack(c["ricci_diagonal"][0]),Q(1,3))
        self.assertEqual(unpack(c["complex_scalar_contraction"]),Q(1,9))
        self.assertFalse(c["ricci_flat"])
        self.assertTrue(sc.verify_ricci([2],[2],["1/2"],1,[1],c))
        self.assertTrue(sc.ricci([2],[2],["1/2"],0,[0])["ricci_flat"])
        with self.assertRaises(ValueError):
            sc.solve([1],[1],[1])


class StabilityTests(unittest.TestCase):
    def test_linear_energy(self):
        P=[[[1],1]]
        c=ms.compare([1],P,[])
        self.assertEqual(unpack(c["negative_residual_pairing"]),Q(1,8))
        self.assertEqual(unpack(c["potential_l2_squared"]),Q(1,2))
        self.assertEqual(unpack(c["density_residual_l2_squared"]),Q(1,32))
        self.assertTrue(ms.verify_comparison([1],P,[],c))

    def test_coupled_and_uniqueness(self):
        P=[[[1,0],1],[[1,1],"1/2"]]
        V=[[[0,1],"1/2"]]
        c=ms.compare([1,1],P,V)
        self.assertFalse(c["same_density"])
        self.assertGreater(unpack(c["negative_residual_pairing"]),0)
        self.assertFalse(ms.verify_comparison([1,1],P,V,dict(c,same_density=True)))
        z=ms.compare([1,1],P,P)
        self.assertTrue(z["same_density"])
        self.assertTrue(z["same_normalized_potential"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_monge_ampere"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
