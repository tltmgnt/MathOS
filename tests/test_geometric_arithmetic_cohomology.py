import copy
import itertools
import unittest
from fractions import Fraction

from mathos.research import cyclic_bundles as cb, polynomial_forms as pf
from mathos.research import characteristic_classes as cc, arithmetic_cohomology as ac
from mathos.research import simplicial_cup as sc
from mathos.research.analytic_intervals import unpack


CIRCLE=[[0,1],[1,2],[0,2]]
TRIANGLE=[[0,1,2]]


class BundleTests(unittest.TestCase):
    def test_mobius_and_trivial_line(self):
        c=cb.classify(CIRCLE,2,[0,0,1])
        self.assertTrue(c["w1_nonzero"])
        self.assertEqual(c["cover_components"],1)
        self.assertTrue(cb.verify(CIRCLE,2,[0,0,1],c))
        t=cb.classify(CIRCLE,2,[0,0,0])
        self.assertFalse(t["w1_nonzero"])
        self.assertEqual(t["cover_components"],2)
        bad=dict(c,w1_nonzero=False)
        self.assertFalse(cb.verify(CIRCLE,2,[0,0,1],bad))

    def test_all_small_cocycles_and_gauges(self):
        for m in (2,3,4):
            for a,b in itertools.product(range(m),repeat=2):
                labels=[a,(a+b)%m,b]
                c=cb.classify(TRIANGLE,m,labels)
                self.assertTrue(c["trivial"])
                for gauge in itertools.product(range(m),repeat=3):
                    g=cb.change_trivialization(TRIANGLE,m,labels,list(gauge))
                    self.assertTrue(cb.verify_gauge(TRIANGLE,m,labels,list(gauge),g))
        with self.assertRaises(ValueError):
            cb.classify(TRIANGLE,2,[0,0,1])

    def test_actual_lift_components(self):
        # Independent graph traversal of the lifted 1-skeleton.
        for m in range(2,9):
            for h in range(m):
                c=cb.classify(CIRCLE,m,[0,0,h])
                adj={v:set() for v in range(3*m)}
                for i,j in cb.lift_facets(CIRCLE,m,[0,0,h]):
                    adj[i].add(j)
                    adj[j].add(i)
                unseen=set(adj)
                count=0
                while unseen:
                    todo=[unseen.pop()]
                    count+=1
                    while todo:
                        new=adj[todo.pop()]&unseen
                        unseen-=new
                        todo.extend(new)
                self.assertEqual(c["cover_components"],count)
        self.assertEqual(cb.classify([[1],[2]],7,[])["cover_components"],14)

    def test_pullback_and_rejections(self):
        c=cb.pullback(CIRCLE,CIRCLE,5,[0,0,1],[1,0,2])
        self.assertTrue(cb.verify_pullback(CIRCLE,CIRCLE,5,[0,0,1],[1,0,2],c))
        # Reversal changes the class sign; collapse kills it.
        self.assertNotEqual(c["source"]["normalized"],c["target"]["normalized"])
        d=cb.pullback(CIRCLE,CIRCLE,5,[0,0,1],[0,0,0])
        self.assertTrue(d["source"]["trivial"])
        self.assertFalse(cb.verify_pullback(CIRCLE,CIRCLE,5,[0,0,1],[0,0,0],c))
        for labels in ([True,0,1],[0,0,2],[0,0]):
            with self.assertRaises(ValueError):
                cb.classify(CIRCLE,2,labels)


class DifferentialTests(unittest.TestCase):
    def test_wedge_sign_and_leibniz(self):
        dx=[[[0,0],[0],1]]
        dy=[[[0,0],[1],1]]
        c=pf.wedge(2,1,1,dx,dy)
        self.assertEqual(c["product"],[[[0,0],[0,1],["1","1"]]])
        self.assertEqual(pf.wedge(2,1,1,dy,dx)["product"][0][2],["-1","1"])
        self.assertEqual(pf.wedge(2,1,1,dx,dx)["product"],[])
        a=[[[2,1],[0],3]]
        b=[[[1,0],[],2]]
        c=pf.wedge(2,1,0,a,b)
        self.assertTrue(pf.verify_wedge(2,1,0,a,b,c))

    def test_affine_contraction(self):
        for n in range(1,5):
            for k in range(n+1):
                for w in itertools.combinations(range(n),k):
                    a=[[[3]*n,list(w),"-2/7"]]
                    c=pf.affine_homotopy(n,k,a)
                    self.assertTrue(pf.verify_affine(n,k,a,c))
        f=[[[0,0],[],7],[[3,0],[],2]]
        c=pf.affine_homotopy(2,0,f)
        self.assertEqual(c["constant"],[[[0,0],[],["7","1"]]])
        a=[[[1,0],[0],1],[[0,1],[1],1]]
        c=pf.affine_homotopy(2,1,a)
        self.assertTrue(c["exact_positive_degree"])
        self.assertEqual(c["homotopy"],[[[0,2],[],["1","2"]],[[2,0],[],["1","2"]]])
        c["homotopy"]=[]
        self.assertFalse(pf.verify_affine(2,1,a,c))

    def test_curvature_gauge_and_bad_data(self):
        a=[[[1,0],[1],1]]
        phi=[[[1,1],[],3]]
        c=pf.abelian_connection(2,a,phi)
        self.assertEqual(c["curvature"],[[[0,0],[0,1],["1","1"]]])
        self.assertTrue(pf.verify_connection(2,a,phi,c))
        c["curvature"]=[]
        self.assertFalse(pf.verify_connection(2,a,phi,c))
        for bad in ([[[1,0],[2],1]],[[[1,0],[0],True]],[[[-1,0],[0],1]]):
            with self.assertRaises(ValueError):
                pf.exterior(2,1,bad)
        self.assertTrue(pf.affine_homotopy(1,1,[[[10**6],[0],1]])["exact_positive_degree"])


class CohomologyTests(unittest.TestCase):
    def test_projective_chern_and_whitney(self):
        d=[1,2]
        a=[[1,2],[-1,3]]
        c=cc.chern_classes(d,a)
        self.assertEqual(c["classes"][1],[[[0,1],5]])
        self.assertEqual(c["classes"][2],[[[0,2],6],[[1,1],1]])
        self.assertTrue(cc.verify_chern(d,a,c))
        self.assertTrue(cc.verify_whitney(d,a[:1],a[1:],cc.whitney_sum(d,a[:1],a[1:])))
        self.assertEqual(cc.tensor_lines(d,[1,2],[-1,-2])["c1"],[])
        self.assertEqual(cc.chern_classes([0],[[100]])["classes"][1],[])
        c["classes"][2]=[]
        self.assertFalse(cc.verify_chern(d,a,c))
        with self.assertRaises(ValueError):
            cc.chern_classes(d,[[True,2]])

    def test_cup_and_leibniz(self):
        c=sc.cup(CIRCLE,0,1,[1,1,1],[1,0,0])
        self.assertTrue(c["both_cocycles"])
        self.assertEqual([unpack(x) for x in c["product"]],[1,0,0])
        self.assertTrue(any(unpack(x) for x in c["class_coordinates"]))
        self.assertTrue(sc.verify_cup(CIRCLE,0,1,[1,1,1],[1,0,0],c))
        c["class_coordinates"]=[["0","1"]]
        self.assertFalse(sc.verify_cup(CIRCLE,0,1,[1,1,1],[1,0,0],c))
        d=sc.cup(TRIANGLE,1,1,[1,2,3],[3,2,1])
        self.assertEqual(d["product"],[["1","1"]])
        self.assertFalse(d["both_cocycles"])
        self.assertEqual(sc.cup([],0,0,[],[])["class_coordinates"],[])

    def test_finite_cyclic_and_continuous_distinction(self):
        c=ac.cyclic_cohomology(3,3,[[1,1],[0,1]])
        self.assertEqual([c["H0_dimension"],c["H1_dimension"],c["H2_dimension"]],[1,1,1])
        self.assertTrue(ac.verify_cyclic(3,3,[[1,1],[0,1]],c))
        c["H1_dimension"]=0
        self.assertFalse(ac.verify_cyclic(3,3,[[1,1],[0,1]],c))
        self.assertEqual(ac.cyclic_cohomology(3,2,[[1]])["H1_dimension"],0)
        self.assertEqual(ac.finite_field_galois(3,5,1,[[1]])["H1_dimension"],1)
        self.assertEqual(ac.cyclic_cohomology(3,3**100,[[1]])["H1_dimension"],1)
        with self.assertRaises(ValueError):
            ac.cyclic_cohomology(3,2,[[1,1],[0,1]])
        with self.assertRaises(ValueError):
            ac.finite_field_galois(3,5,1,[[0]])

    def test_kummer_against_prime_field_power_classes(self):
        for p in (3,5,7,11,13,17):
            for l in (2,3,5,7):
                if p==l:
                    continue
                c=ac.kummer(p,1,l)
                powers={pow(x,l,p) for x in range(1,p)}
                self.assertEqual(c["square_or_power_class_count"],(p-1)//len(powers))
                self.assertTrue(ac.verify_kummer(p,1,l,c))
        self.assertEqual(ac.kummer(2,2,3)["square_or_power_class_count"],3)
        self.assertEqual(ac.kummer(2,1,3)["square_or_power_class_count"],1)
        with self.assertRaises(ValueError):
            ac.kummer(3,1,3)

    def test_gap_overlay_no_promotion(self):
        from mathos.research import topological_gaps
        r=topological_gaps.infrastructure_report()
        self.assertEqual(r["canonical_claim_promotions"],0)
        self.assertEqual(r["joint"]["status"],"BLOCKED")
        self.assertEqual(set(r["scoped_geometric_arithmetic"]["track_relevance"]),set(topological_gaps.TRACKS))


if __name__=="__main__":
    unittest.main()
