import copy
import itertools
import unittest
from fractions import Fraction

from mathos.research import nonabelian_forms as nf, periodic_sobolev as ps
from mathos.research import torus_de_rham as td
from mathos.research.analytic_intervals import unpack


def term(n,w,c=1,e=None):
    return [[0]*n if e is None else e,w,c]


def zero(r):
    return [[[] for _ in range(r)] for _ in range(r)]


class NonabelianTests(unittest.TestCase):
    def test_noncommuting_constant_connection(self):
        a=zero(2)
        a[0][1]=[term(2,[0])]
        a[1][0]=[term(2,[1])]
        c=nf.connection(2,2,a)
        self.assertEqual(c["curvature"][0][0],[[[0,0],[0,1],["1","1"]]])
        self.assertEqual(c["curvature"][1][1],[[[0,0],[0,1],["-1","1"]]])
        self.assertTrue(nf.verify_connection(2,2,a,c))
        b=zero(2)
        b[0][1]=[term(2,[])]
        w=nf.covariant(2,2,a,0,b)
        self.assertEqual(w["square"][0][1],[[[0,0],[0,1],["2","1"]]])
        self.assertTrue(nf.verify_covariant(2,2,a,0,b,w))
        c["curvature"][0][0]=[]
        self.assertFalse(nf.verify_connection(2,2,a,c))

    def test_polynomial_gauge(self):
        n=3
        a=zero(2)
        a[0][1]=[term(n,[1],2,[0,0,1])]
        a[1][0]=[term(n,[2],3,[0,1,0])]
        g,h=zero(2),zero(2)
        for j in range(2):
            g[j][j]=h[j][j]=[term(n,[])]
        g[0][1]=[term(n,[],1,[1,0,0])]
        h[0][1]=[term(n,[],-1,[1,0,0])]
        c=nf.gauge(n,2,a,g,h)
        self.assertTrue(nf.verify_gauge(n,2,a,g,h,c))
        pure=nf.gauge(n,2,zero(2),g,h)
        self.assertEqual(pure["changed_curvature"],zero(2))
        with self.assertRaises(ValueError):
            nf.gauge(n,2,a,g,g)
        c["changed_curvature"]=zero(2)
        self.assertFalse(nf.verify_gauge(n,2,a,g,h,c))

    def test_trace_and_transgression(self):
        a=zero(2)
        a[0][1]=[term(4,[1],1,[1,0,0,0])]
        a[1][0]=[term(4,[3],1,[0,0,1,0])]
        c=nf.chern_weil(4,2,a,2)
        self.assertIn([[0,0,0,0],[0,1,2,3],["2","1"]],c["trace_form"])
        self.assertTrue(nf.verify_chern_weil(4,2,a,2,c))
        w=nf.transgression(4,2,zero(2),a,2)
        self.assertTrue(nf.verify_transgression(4,2,zero(2),a,2,w))
        self.assertTrue(w["transgression"])
        w["transgression"]=[]
        self.assertFalse(nf.verify_transgression(4,2,zero(2),a,2,w))
        self.assertEqual(nf.chern_weil(4,2,a,10**6)["trace_form"],[])
        with self.assertRaises(ValueError):
            nf.chern_weil(4,2,a,True)

    def test_scalar_case_and_odd_top_transgression(self):
        a=[[[term(3,[1],1,[1,0,0]),term(3,[2])]]]
        c=nf.connection(3,1,a)
        self.assertEqual(c["curvature"][0][0],[[[0,0,0],[0,1],["1","1"]]])
        w=nf.transgression(3,1,zero(1),a,2)
        self.assertEqual(w["trace_second"],[])
        self.assertTrue(w["transgression"])
        self.assertTrue(nf.verify_transgression(3,1,zero(1),a,2,w))


class SobolevTests(unittest.TestCase):
    def test_rellich_and_huge_cutoff(self):
        c=ps.rellich(3,2,0,100,"1/100")
        self.assertTrue(ps.verify_rellich(3,2,0,100,"1/100",c))
        self.assertLess(unpack(c["tail_squared_bound"]),Fraction(1,40000))
        self.assertGreater(ps.rellich(3,1,0,1,Fraction(1,10**100))["cutoff"],10**99)
        for args in ((0,1,0,1,1),(1,1,1,1,1),(1,1,0,-1,1),(1,1,0,1,0)):
            with self.assertRaises(ValueError):
                ps.rellich(*args)

    def test_time_cell_exact_variance(self):
        args=(1,1,0,0,1,1,1,1)
        c=ps.time_space(*args)
        rows=[{"k":[0],"coefficients":[[0,0],[1,0]]}]
        w=ps.locate(*args,rows,c)
        self.assertTrue(ps.verify_location(*args,rows,c,w))
        M=c["time_cells"]
        self.assertEqual(unpack(w["error_squared"]),Fraction(1,12*M*M))
        self.assertEqual(unpack(w["energy"]),Fraction(1,3))
        self.assertEqual(unpack(w["derivative_energy"]),1)
        w["error_squared"]=["0","1"]
        self.assertFalse(ps.verify_location(*args,rows,c,w))

    def test_high_modes_and_weak_time_derivative(self):
        args=(1,1,0,2,1,1,1,1)
        c=ps.time_space(*args)
        rows=[{"k":[10],"coefficients":[["1/100",0]]},
              {"k":[-10],"coefficients":[["1/100",0]]}]
        w=ps.locate(*args,rows,c)
        self.assertEqual(unpack(w["tail_squared"]),Fraction(1,5000))
        self.assertEqual(w["cell_averages"],[])
        self.assertTrue(ps.verify_location(*args,rows,c,w))
        with self.assertRaises(ValueError):
            ps.locate(*args,rows[:1],c)
        with self.assertRaises(ValueError):
            ps.locate(*args,[{"k":[0],"coefficients":[[2,0]]}],c)
        self.assertFalse(ps.verify_time_space(*args,dict(c,time_cells=0)))

    def test_product_limit(self):
        c=ps.product_limit(3,"1/100")
        self.assertEqual(unpack(c["product_error_bound"]),Fraction(3,50))
        self.assertTrue(ps.verify_product_limit(3,"1/100",c))
        self.assertFalse(ps.verify_product_limit(2,"1/100",c))


class TorusTests(unittest.TestCase):
    def test_global_period_class_and_exact_part(self):
        a=[term(2,[0],3),term(2,[0],2,[2,-1]),term(2,[1],-1,[2,-1])]
        c=td.comparison(2,1,a)
        self.assertTrue(c["closed"])
        self.assertFalse(c["exact"])
        self.assertEqual(c["normalized_periods"],[[[0,0],[0],["3","1"]]])
        self.assertEqual(c["homotopy"],[[[2,-1],[],["1","1"]]])
        self.assertTrue(td.verify_comparison(2,1,a,c))
        c["normalized_periods"]=[]
        self.assertFalse(td.verify_comparison(2,1,a,c))
        b=td.comparison(2,1,[term(2,[1],1,[1,0])])
        self.assertFalse(b["closed"])
        self.assertNotIn("normalized_periods",b)

    def test_laurent_contraction_many_modes(self):
        for e in itertools.product(range(-2,3),repeat=3):
            for k in range(4):
                for w in itertools.combinations(range(3),k):
                    a=[term(3,list(w),"7/3",list(e))]
                    c=td.comparison(3,k,a)
                    self.assertTrue(td.verify_comparison(3,k,a,c))
        self.assertEqual(td.comparison(100,50,[])["betti"],__import__("math").comb(100,50))

    def test_ring_and_monomial_pullback(self):
        a=[term(2,[0]),term(2,[0],2,[2,0])]
        b=[term(2,[1],3)]
        c=td.cup(2,1,1,a,b)
        self.assertEqual(c["class_product"],[[[0,0],[0,1],["3","1"]]])
        self.assertTrue(td.verify_cup(2,1,1,a,b,c))
        w=td.pullback(2,2,[[2,1],[-1,3]],2,[term(2,[0,1])])
        self.assertEqual(w["source_class"],[[[0,0],[0,1],["7","1"]]])
        self.assertTrue(td.verify_pullback(2,2,[[2,1],[-1,3]],2,[term(2,[0,1])],w))
        # A nonzero target Laurent mode can map to the zero exponent;
        # its exact differential still maps to zero.
        v=[term(2,[0],1,[1,-1]),term(2,[1],-1,[1,-1])]
        self.assertEqual(td.pullback(1,2,[[1],[1]],1,v)["source_class"],[])
        with self.assertRaises(ValueError):
            td.cup(2,1,1,[term(2,[1],1,[1,0])],b)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        r=tg.infrastructure_report()
        self.assertEqual(r["canonical_claim_promotions"],0)
        self.assertEqual(r["joint"]["status"],"BLOCKED")
        self.assertEqual(set(r["scoped_nonabelian_sobolev"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
