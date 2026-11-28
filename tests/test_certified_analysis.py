import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research.certified_convergence import (
    value,modulus,verify_modulus,series_modulus,verify_series_modulus,
    enclose_series,verify_enclosure,uniform_geometric,verify_uniform_geometric,
)
from mathos.research.polynomial_analysis import (
    evaluate,polynomial_bounds,verify_bounds,continuity,verify_continuity,
    differentiation,verify_differentiation,polynomial_geometric,
    verify_polynomial_geometric,
)


class AnalysisTests(unittest.TestCase):
    def test_sequence_moduli(self):
        for s in [
            {"kind":"geometric","amplitude":-3,"ratio":"-2/3","limit":"5/7"},
            {"kind":"geometric","amplitude":1,"ratio":0,"limit":2},
            {"kind":"reciprocal","amplitude":7,"power":3,"limit":-2},
            {"kind":"reciprocal","amplitude":0,"power":1,"limit":5},
        ]:
            for eps in ("1/10","1/10000"):
                for cauchy in (False,True):
                    c=modulus(s,eps,cauchy=cauchy)
                    self.assertTrue(verify_modulus(s,eps,json.loads(json.dumps(c)),cauchy=cauchy))
                    n=c["index"]
                    for j in (n,n+1,n+10):
                        v=value(s,j)
                        self.assertLess(abs(v-(value(s,n+20) if cauchy else Q(s["limit"]))),Q(eps))
                    bad=copy.deepcopy(c)
                    bad["index"]+=1
                    self.assertFalse(verify_modulus(s,eps,bad,cauchy=cauchy))

    def test_large_modulus_without_enumerating_indices(self):
        s={"kind":"reciprocal","amplitude":1,"power":1,"limit":0}
        c=modulus(s,Q(1,10**80))
        self.assertEqual(c["index"],10**80)
        self.assertTrue(verify_modulus(s,Q(1,10**80),c))
        self.assertFalse(verify_modulus(s,Q(1,10**79),c))

    def test_geometric_series(self):
        s={"kind":"geometric","amplitude":2,"ratio":"-1/2"}
        c=series_modulus(s,"1/100")
        self.assertEqual(c["terms"],9)
        self.assertTrue(verify_series_modulus(s,"1/100",c))
        e=enclose_series(s,c["terms"])
        self.assertTrue(verify_enclosure(s,c["terms"],e))
        self.assertEqual(unpack(e["exact"]),Q(4,3))
        lo,hi=map(unpack,e["interval"])
        self.assertLessEqual(lo,Q(4,3))
        self.assertGreaterEqual(hi,Q(4,3))
        e["tail"]=["0","1"]
        self.assertFalse(verify_enclosure(s,c["terms"],e))

    def test_p_series_tail_and_sign(self):
        s={"kind":"p_series","amplitude":1,"power":2}
        c=series_modulus(s,"1/1000")
        self.assertEqual(c["terms"],1001)
        self.assertTrue(verify_series_modulus(s,"1/1000",c))
        for a in (1,-1,0):
            t={**s,"amplitude":a}
            for n in (0,1,100):
                e=enclose_series(t,n)
                lo,hi=map(unpack,e["interval"])
                partial=sum((Q(a,j*j) for j in range(1,201)),Q(0))
                self.assertLessEqual(lo,partial)
                self.assertGreaterEqual(hi,partial)
                self.assertTrue(verify_enclosure(t,n,e))
        with self.assertRaises(ValueError):
            series_modulus({**s,"power":1},1)

    def test_polynomial_continuity_and_derivative(self):
        p=[1,-3,2]
        interval=[-2,3]
        b=polynomial_bounds(p,interval)
        self.assertEqual(unpack(b["absolute_bound"]),28)
        self.assertEqual(unpack(b["lipschitz"]),15)
        self.assertTrue(verify_bounds(p,interval,b))
        c=continuity(p,interval,"1/100")
        delta=unpack(c["delta"])
        self.assertEqual(delta,Q(1,1500))
        self.assertTrue(verify_continuity(p,interval,"1/100",c))
        self.assertLess(abs(evaluate(p,1+delta/2)-evaluate(p,1)),Q(1,100))
        d=differentiation(p,2,"1/100")
        self.assertEqual(unpack(d["derivative"]),5)
        self.assertEqual(unpack(d["remainder_factor"]),2)
        self.assertTrue(verify_differentiation(p,2,"1/100",d))
        for h in (-unpack(d["delta"])/2,unpack(d["delta"])/2):
            self.assertLess(abs((evaluate(p,2+h)-evaluate(p,2))/h-5),Q(1,100))
        d["derivative"]=["0","1"]
        self.assertFalse(verify_differentiation(p,2,"1/100",d))
        self.assertEqual(unpack(continuity([5],interval,1)["delta"]),1)
        self.assertEqual(unpack(differentiation([],0,1)["derivative"]),0)

    def test_uniform_geometric_polynomial(self):
        c=uniform_geometric(2,"1/2","1/1000")
        self.assertTrue(verify_uniform_geometric(2,"1/2","1/1000",c))
        amp=[1,1]
        ratio=[0,"1/2"]
        interval=[-1,1]
        c=polynomial_geometric(amp,ratio,interval,"1/1000")
        self.assertEqual(c["status"],"uniform_tail")
        self.assertTrue(verify_polynomial_geometric(amp,ratio,interval,"1/1000",c))
        n=c["modulus"]["terms"]
        for x in (Q(-1),Q(-1,3),Q(0),Q(1)):
            a,r=evaluate(amp,x),evaluate(ratio,x)
            self.assertLess(abs(a*r**n/(1-r)),Q(1,1000))
        c["modulus"]["terms"]=0
        self.assertFalse(verify_polynomial_geometric(amp,ratio,interval,"1/1000",c))
        self.assertEqual(polynomial_geometric(amp,[0,1],interval,1)["status"],"inconclusive")

    def test_invalid_input_and_degrees(self):
        with self.assertRaises(ValueError):
            modulus({"kind":"geometric","amplitude":1,"ratio":1,"limit":0},1)
        with self.assertRaises(ValueError):
            uniform_geometric(1,0,0)
        with self.assertRaises(ValueError):
            polynomial_bounds([0.1],[0,1])
        with self.assertRaises(ValueError):
            continuity([1],[1,0],1)
        p=[0]*300+[1]
        d=differentiation(p,1,"1/100")
        self.assertEqual(unpack(d["derivative"]),300)
        self.assertEqual(unpack(d["remainder_factor"]),2**300-301)
        self.assertTrue(verify_differentiation(p,1,"1/100",d))


if __name__=="__main__":
    unittest.main()
