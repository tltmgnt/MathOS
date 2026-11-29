import unittest
from fractions import Fraction as Q
from mathos.research import kaehler_symbols as ks, dolbeault_hodge as dh, fubini_study as fs
from mathos.research.analytic_intervals import unpack


class SymbolTests(unittest.TestCase):
    def test_weighted_commutators(self):
        c=ks.identities([2,"3/2"],[2,1,-1,3])
        self.assertEqual(c["basis_vectors_checked"],16)
        self.assertEqual(unpack(c["de_rham_eigenvalue"]),Q(55,6))
        self.assertEqual(unpack(c["dolbeault_eigenvalue"]),Q(55,12))
        self.assertTrue(ks.verify_identities([2,"3/2"],[2,1,-1,3],c))
        self.assertFalse(ks.verify_identities([2,"3/2"],[2,1,-1,3],dict(c,ricci_flat=False)))

    def test_zero_mode(self):
        c=ks.identities([1,3],[0,0,0,0])
        self.assertEqual(unpack(c["de_rham_eigenvalue"]),0)
        self.assertTrue(c["lefschetz_commutator_verified"])

    def test_star(self):
        c=ks.star([2,3],[0])
        self.assertEqual(c["complement"],[1,2,3])
        self.assertEqual(unpack(c["coefficient"]),3)
        self.assertEqual(c["star_square_sign"],-1)
        self.assertTrue(ks.verify_star([2,3],[0],c))
        self.assertEqual(unpack(ks.star([2,3],[1])["coefficient"]),-3)

    def test_invalid(self):
        for m,k in (([0],[0,0]),([1],[1]),([1],[True,0])):
            with self.assertRaises(ValueError):
                ks.identities(m,k)
        with self.assertRaises(ValueError):
            ks.star([1],[1,1])


class HodgeTests(unittest.TestCase):
    def test_decomposition(self):
        rows=[[[0,0],[1],[2,0]],[[2,0],[1],[3,4]]]
        c=dh.hodge([2],0,1,rows,2)
        self.assertEqual(c["harmonic_dimension"],1)
        self.assertEqual(list(map(unpack,c["norm_squares"])),[29,4,25,0])
        self.assertTrue(dh.verify_hodge([2],0,1,rows,2,c))
        self.assertFalse(dh.verify_hodge([2],0,1,rows,2,dict(c,harmonic_dimension=2)))

    def test_mixed_exact_coexact(self):
        rows=[[[1,0,1,0],[1],[1,0]]]
        c=dh.hodge([1,1],0,1,rows)
        self.assertEqual(list(map(unpack,c["norm_squares"])),[2,0,1,1])
        self.assertLessEqual(unpack(c["green_sobolev_squared"]),unpack(c["squared_estimate_constant"])*unpack(c["input_sobolev_squared"]))
        with self.assertRaises(ValueError):
            dh.hodge([1,1],1,0,rows)


class GeometryTests(unittest.TestCase):
    def test_nonflat_metric(self):
        p=[[1,0],[0,1]]
        c=fs.geometry(p)
        self.assertEqual(unpack(c["determinant"]),Q(1,27))
        self.assertEqual(unpack(c["positive_metric_lower_bound"]),Q(1,9))
        self.assertEqual(c["einstein_constant"],3)
        self.assertEqual(c["complex_scalar_contraction"],6)
        self.assertTrue(fs.verify_geometry(p,c))
        self.assertFalse(fs.verify_geometry(p,dict(c,einstein_constant=0)))

    def test_origin(self):
        c=fs.geometry([[0,0]])
        self.assertEqual(unpack(c["determinant"]),1)
        self.assertEqual(c["einstein_constant"],2)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_kaehler_analysis"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
