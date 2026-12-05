import unittest
from mathos.research import elliptic_galois as eg, modular_hecke as mh, padic_iwasawa as pi
from mathos.research.bsd_engine import curve


class GaloisTests(unittest.TestCase):
    def test_actual_two_torsion(self):
        c=eg.frobenius(curve(-1,0),5,2)
        self.assertTrue(c["conjugacy_class_resolved"])
        self.assertEqual(c["possible_classes"][0]["matrix"],[[1,0],[0,1]])
        self.assertEqual(c["possible_classes"][0]["cohomology"]["H0_dimension"],2)
        self.assertTrue(eg.verify_frobenius(curve(-1,0),5,2,1,c))

    def test_irreducible_cubic(self):
        c=eg.frobenius(curve(1,1),5,2,3)
        self.assertEqual(c["possible_classes"][0]["extension_action"],[[1,0],[0,1]])
        self.assertFalse(c["global_representation_verified"])

    def test_separable_frobenius(self):
        c=eg.frobenius(curve(-1,0),5,3,8)
        self.assertTrue(c["conjugacy_class_resolved"])
        self.assertEqual(c["possible_classes"][0]["extension_action"],[[1,0],[0,1]])
        self.assertFalse(eg.verify_frobenius(curve(-1,0),5,3,8,dict(c,global_representation_verified=True)))
        with self.assertRaises(ValueError):
            eg.frobenius(curve(-1,0),5,5)

    def test_repeated_root_ambiguity(self):
        c=eg.frobenius(curve(0,2),7,3)
        self.assertFalse(c["conjugacy_class_resolved"])
        self.assertEqual(len(c["possible_classes"]),2)
        d=eg.frobenius(curve(0,1),7,3)
        self.assertTrue(d["conjugacy_class_resolved"])
        self.assertEqual(d["possible_classes"][0]["cohomology"]["H0_dimension"],1)


class ModularTests(unittest.TestCase):
    def test_independent_eta_twists(self):
        for d in (1,3,5,7,15):
            c=mh.expansion(d,100)
            self.assertTrue(c["prefix_matches"])
            self.assertTrue(mh.verify_expansion(d,100,c))
        self.assertEqual(mh.expansion(1,5)["twisted_coefficients"],[1,0,0,0,-2])

    def test_hecke_good_and_bad(self):
        for p in (2,3,5,7):
            c=mh.hecke(5,p,20)
            self.assertTrue(c["prefix_eigenidentity"])
            self.assertEqual(c["operator"],"U_p" if p in (2,5) else "T_p")
            self.assertTrue(mh.verify_hecke(5,p,20,c))
            self.assertFalse(c["full_modularity_proved"])


class PadicTests(unittest.TestCase):
    def test_measure_refinement(self):
        for p,c in ((2,3),(3,2),(5,3)):
            w=pi.refinement(p,c,3)
            self.assertTrue(w["marginal_matches"])
            self.assertEqual(sum(w["fine"]["twice_masses"]),c-1)
            self.assertTrue(pi.verify_refinement(p,c,3,w))
        with self.assertRaises(ValueError):
            pi.distribution(3,6,2)

    def test_amice_precision(self):
        for p,c in ((2,3),(3,2)):
            for units in (False,True):
                a=pi.amice(p,c,5,3,3,units)
                b=pi.amice(p,c,6,3,3,units)
                self.assertEqual(a["coefficients_mod"],b["coefficients_mod"])
                self.assertTrue(pi.verify_amice(p,c,5,3,3,units,a))
                self.assertFalse(pi.verify_amice(p,c,5,3,3,units,dict(a,elliptic_padic_lfunction_verified=True)))
        with self.assertRaises(ValueError):
            pi.amice(2,3,2,3,3)

    def test_iwasawa_invariants(self):
        w=pi.polynomial_invariants(3,4,[27,9,3,6])
        self.assertEqual((w["mu"],w["lambda"]),(1,2))
        self.assertTrue(pi.verify_invariants(3,4,[27,9,3,6],w))
        u=pi.polynomial_invariants(3,4,[0,0])
        self.assertIsNone(u["mu"])
        self.assertEqual(u["mu_lower"],4)
        self.assertIsNone(u["lambda"])

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        w=tg.infrastructure_report()
        self.assertEqual(w["canonical_claim_promotions"],0)
        self.assertEqual(w["joint"]["status"],"BLOCKED")
        self.assertEqual(set(w["scoped_modular_iwasawa"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
