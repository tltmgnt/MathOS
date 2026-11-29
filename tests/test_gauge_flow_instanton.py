import unittest
from fractions import Fraction as Q
from mathos.research import homogeneous_gauge_flow as gf, bpst_instanton as bi
from mathos.research import instanton_energy as ie
from mathos.research.analytic_intervals import unpack


class FlowTests(unittest.TestCase):
    def test_isotropic_gradient(self):
        A=[[1,0,0],[0,1,0],[0,0,1]]
        c=gf.snapshot(A)
        self.assertEqual(unpack(c["energy_density"]),Q(3,2))
        self.assertEqual(unpack(c["energy_derivative"]),-12)
        self.assertEqual([[unpack(x) for x in row] for row in c["negative_gradient"]],
                         [[-2,0,0],[0,-2,0],[0,0,-2]])
        self.assertTrue(gf.verify_snapshot(A,c))
        self.assertFalse(gf.verify_snapshot(A,dict(c,stationary=True)))

    def test_nonorthogonal_and_commuting(self):
        A=[[1,2,3],[3,-1,1],[0,2,0]]
        c=gf.snapshot(A)
        self.assertLess(unpack(c["energy_derivative"]),0)
        # A common proper cyclic rotation preserves energy and dissipation.
        r=gf.snapshot([a[1:]+a[:1] for a in A])
        self.assertEqual(c["energy_density"],r["energy_density"])
        self.assertEqual(c["energy_derivative"],r["energy_derivative"])
        self.assertTrue(gf.snapshot([[1,2,3],[2,4,6]])["stationary"])

    def test_exact_flow(self):
        c=gf.isotropic(1,1,48)
        self.assertEqual(unpack(c["amplitude_squared"]),Q(1,5))
        self.assertEqual(unpack(c["energy_density"]),Q(3,50))
        self.assertEqual(unpack(c["energy_derivative"]),Q(-12,125))
        self.assertTrue(gf.verify_isotropic(1,1,48,c))
        with self.assertRaises(ValueError):
            gf.isotropic(1,-1)

    def test_covariant_laplacian(self):
        A=[[1,0,0],[0,1,0],[0,0,1]]
        c=gf.covariant_laplacian(A,[1,2,3])
        self.assertEqual(list(map(unpack,c["image"])),[2,4,6])
        self.assertEqual(unpack(c["quadratic_form"]),28)
        self.assertTrue(gf.verify_laplacian(A,[1,2,3],c))


class InstantonTests(unittest.TestCase):
    def test_curvature_origin_and_scale(self):
        c=bi.instanton(2,[0,0,0,0])
        self.assertEqual(unpack(c["curvature_norm_squared"]),6)
        self.assertTrue(c["self_dual"])
        self.assertTrue(c["yang_mills_equation"])
        self.assertTrue(bi.verify_symbol_identity(c["global_symbol_certificate"]))
        self.assertFalse(bi.verify_symbol_identity(dict(c["global_symbol_certificate"],pairs_checked=5)))
        self.assertTrue(bi.verify_instanton(2,[0,0,0,0],c))
        self.assertFalse(bi.verify_instanton(2,[0,0,0,0],dict(c,bianchi=False)))

    def test_off_axis(self):
        x=[1,-2,"1/2",3]
        c=bi.instanton("3/2",x)
        self.assertEqual(unpack(c["curvature_norm_squared"]),96*Q(3,2)**4/Q(33,2)**4)
        with self.assertRaises(ValueError):
            bi.instanton(0,x)

    def test_energy_splitting(self):
        c=bi.instanton(1,[0,0,0,0])
        F=[[unpack(x) for x in row["curvature"]] for row in c["curvature"]]
        d=ie.duality(F)
        self.assertEqual(unpack(d["energy_excess"]),0)
        self.assertTrue(d["self_dual"])
        F[0]=[0,0,0]
        m=ie.duality(F)
        self.assertGreater(unpack(m["energy_excess"]),0)
        self.assertTrue(ie.verify_duality(F,m))
        self.assertFalse(m["global_integrality_certified"])

    def test_concentration_and_local_bound(self):
        c=ie.concentration(1,1,1)
        self.assertEqual(unpack(c["energy_fraction_inside"]),Q(1,2))
        self.assertEqual(unpack(c["energy_fraction_outside"]),Q(1,2))
        self.assertEqual(unpack(c["centered_R4_curvature_upper"]),192)
        d=ie.concentration("1/100",1,1)
        self.assertLess(unpack(d["energy_fraction_outside"]),Q(1,100000))
        self.assertEqual(unpack(d["wasserstein_one_upper"]),Q(1,50))
        self.assertTrue(ie.verify_concentration("1/100",1,1,d))
        self.assertFalse(ie.verify_concentration("1/100",1,1,dict(d,signed_instanton_charge=2)))

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_gauge_flow_instanton"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
