import unittest
from fractions import Fraction

from mathos.research import riemannian_jets as rj, global_flat_bundles as gb
from mathos.research import flat_hodge as fh, geometric_flow as gf
from mathos.research.analytic_intervals import unpack


def term(n,e=None,c=1):
    return [[0]*n if e is None else e,[],c]


def coframe(p):
    return [[[term(2)],p],[[],[term(2)]]]


class MetricTests(unittest.TestCase):
    def test_flat_and_nonflat_metrics(self):
        flat=coframe([term(2,[0,2])])
        for point in ([0,0],[1,2],["-2/3","5/7"]):
            c=rj.geometry(2,flat,point)
            self.assertEqual(unpack(c["scalar_curvature"]),0)
            self.assertTrue(rj.verify(2,flat,point,None,c))
        curved=coframe([term(2,[1,0])])
        for point in ([0,0],[1,2],["-2/3","5/7"]):
            c=rj.geometry(2,curved,point)
            self.assertEqual(unpack(c["scalar_curvature"]),-2)
            self.assertTrue(rj.verify(2,curved,point,None,c))
            c["scalar_curvature"]=["0","1"]
            self.assertFalse(rj.verify(2,curved,point,None,c))

    def test_laplacian_and_invalid_coframe(self):
        f=[term(2,[2,0]),term(2,[0,2])]
        c=rj.geometry(2,coframe([]),[0,0],f)
        self.assertEqual(unpack(c["laplace_beltrami"]),4)
        self.assertTrue(rj.verify(2,coframe([]),[0,0],f,c))
        with self.assertRaises(ValueError):
            rj.geometry(2,[[[],[]],[[],[term(2)]]],[0,0])
        with self.assertRaises(ValueError):
            rj.geometry(2,coframe([]),[True,0])


class BundleTests(unittest.TestCase):
    def test_global_holonomy_and_parallel_sections(self):
        G=[[[1,1],[0,1]],[[1,2],[0,1]]]
        H=[[[1,-1],[0,1]],[[1,-2],[0,1]]]
        c=gb.bundle(2,2,G,H)
        self.assertTrue(gb.verify_bundle(2,2,G,H,c))
        w=gb.transition(2,2,G,H,[10**40,-3],[-10**40,4])
        self.assertEqual(unpack(w["composite"][0][1]),2)
        self.assertTrue(gb.verify_transition(2,2,G,H,[10**40,-3],[-10**40,4],w))
        p=gb.parallel_sections(2,2,G,H)
        self.assertEqual(p["dimension"],1)
        self.assertTrue(gb.verify_parallel(2,2,G,H,p))
        p["dimension"]=2
        self.assertFalse(gb.verify_parallel(2,2,G,H,p))
        sign=gb.parallel_sections(1,1,[[[-1]]],[[[-1]]])
        self.assertEqual(sign["dimension"],0)

    def test_invalid_and_chart(self):
        G=[[[1,1],[0,1]],[[1,0],[1,1]]]
        H=[[[1,-1],[0,1]],[[1,0],[-1,1]]]
        with self.assertRaises(ValueError):
            gb.bundle(2,2,G,H)
        with self.assertRaises(ValueError):
            gb.bundle(1,2,G[:1],G[:1])
        c=gb.chart_overlap(2,["1/3","2/3"],[0,0],[2,-3])
        self.assertEqual(c["translation"],[-2,3])
        self.assertTrue(gb.verify_chart(2,["1/3","2/3"],[0,0],[2,-3],c))


class HodgeTests(unittest.TestCase):
    def test_exact_coexact_and_harmonic(self):
        rows=[[[0,0],[0],[3,0]],[[1,0],[0],[1,0]],[[-1,0],[0],[1,0]],
              [[1,0],[1],[0,2]],[[-1,0],[1],[0,-2]]]
        c=fh.hodge(2,1,rows)
        self.assertEqual(c["harmonic_dimension"],2)
        self.assertEqual(len(c["harmonic"]),1)
        self.assertEqual(len(c["exact"]),2)
        self.assertEqual(len(c["coexact"]),2)
        self.assertEqual(unpack(c["norm_squared"]),19)
        self.assertTrue(fh.verify_hodge(2,1,rows,c))
        c["coexact"]=[]
        self.assertFalse(fh.verify_hodge(2,1,rows,c))
        with self.assertRaises(ValueError):
            fh.hodge(2,1,rows[:-1])

    def test_elliptic_high_frequency_and_edge_degrees(self):
        rows=[[[10**10,0],[],[1,2]],[[-10**10,0],[],[1,-2]]]
        c=fh.elliptic_estimate(2,0,rows,3)
        self.assertLessEqual(unpack(c["green_squared"]),unpack(c["bound_squared"]))
        self.assertTrue(fh.verify_elliptic(2,0,rows,3,c))
        self.assertEqual(fh.hodge(2,3,[])["harmonic_dimension"],0)
        self.assertEqual(fh.hodge(0,0,[[[],[],[2,0]]])["harmonic_dimension"],1)

    def test_yang_mills_heat_sector(self):
        X=[[0,1],[-1,0]]
        rows=[[[2,0],[1],[1,0]],[[-2,0],[1],[1,0]]]
        c=fh.abelian_sector_yang_mills(2,2,X,rows)
        self.assertEqual(c["energy_terms"],[{"decay_rate":8,"coefficient":["8","1"]}])
        self.assertTrue(fh.verify_yang_mills(2,2,X,rows,c))
        with self.assertRaises(ValueError):
            fh.abelian_sector_yang_mills(2,2,X,[[[2,0],[0],[1,0]],[[-2,0],[0],[1,0]]])
        with self.assertRaises(ValueError):
            fh.abelian_sector_yang_mills(2,2,[[1,0],[0,1]],rows)


class FlowTests(unittest.TestCase):
    def test_product_ricci_flow(self):
        f=[{"kind":"sphere","dimension":3,"scale":4},{"kind":"torus","dimension":2,"scale":3}]
        c=gf.ricci_flow(f,"1/2")
        self.assertEqual(unpack(c["first_extinction"]),1)
        self.assertEqual(unpack(c["scalar_curvature"]),3)
        self.assertEqual(unpack(c["volume_ratio_squared"]),Fraction(1,8))
        self.assertTrue(gf.verify_ricci(f,"1/2",c))
        w=gf.interval_geometry(f,0,"1/2")
        self.assertEqual(unpack(w["sectional_upper"]),Fraction(1,2))
        self.assertTrue(gf.verify_interval(f,0,"1/2",w))
        with self.assertRaises(ValueError):
            gf.ricci_flow(f,1)
        with self.assertRaises(ValueError):
            gf.interval_geometry(f,"1/2",0)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_global_geometry"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
