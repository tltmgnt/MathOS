import copy
import json
import unittest
from fractions import Fraction as Q
from itertools import islice

from mathos.research.analytic_intervals import unpack
from mathos.research import step_measure as m, weak_compactness as w
from mathos.research.infinite_hilbert import _entry,_vector


class MeasureCompactnessTests(unittest.TestCase):
    def test_exact_integrals_and_projection(self):
        f={"partition":[0,"1/3",1],"values":[2,-1]}
        g={"partition":[0,"1/2",1],"values":[1,4]}
        self.assertEqual(m.integral(f),0)
        self.assertEqual(m.lp_power(f,2),2)
        self.assertEqual(m.inner_product(f,g),Q(-3,2))
        c=m.conditional_expectation(f,[0,"1/2",1])
        self.assertEqual(list(map(unpack,c["projection"]["values"])),[1,-1])
        self.assertEqual(unpack(c["error_squared"]),1)
        self.assertTrue(m.verify_projection(f,[0,"1/2",1],json.loads(json.dumps(c))))
        c["error_squared"]=["0","1"]
        self.assertFalse(m.verify_projection(f,[0,"1/2",1],c))

    def test_dyadic_convergence(self):
        f={"partition":[0,"1/3",1],"values":[2,-1]}
        c=m.dyadic_modulus(f,"1/10")
        self.assertTrue(m.verify_dyadic_modulus(f,"1/10",c))
        self.assertEqual(c["level"],10)
        self.assertLess(unpack(c["error_squared_bound"]),Q(1,100))
        for level in (10,11):
            grid=[Q(i,2**level) for i in range(2**level+1)]
            actual=m.conditional_expectation(f,grid)
            self.assertLess(unpack(actual["error_squared"]),Q(1,100))
        big=m.dyadic_modulus(f,Q(1,10**150))
        self.assertGreater(big["level"],900)
        self.assertTrue(m.verify_dyadic_modulus(f,Q(1,10**150),big))

    def test_distributional_jump(self):
        f={"partition":[0,"1/3",1],"values":[2,-1]}
        test={"partition":[0,"1/2",1],"values":[0,1,0]}
        c=m.distributional_derivative(f,test)
        self.assertEqual(unpack(c["pairing"]),-2)
        self.assertEqual(unpack(c["negative_integral"]),-2)
        self.assertEqual(unpack(c["total_variation"]),3)
        self.assertTrue(m.verify_derivative(f,test,c))
        c["jumps"]=[]
        self.assertFalse(m.verify_derivative(f,test,c))
        with self.assertRaises(ValueError):
            m.distributional_derivative(f,{"partition":[0,1],"values":[1,0]})

    def test_compact_weighted_ball(self):
        c=w.compactness(4,2,1)
        self.assertEqual(c["dimension"],4)
        self.assertTrue(w.verify_compactness(4,2,1,c))
        self.assertLess(unpack(c["tail_squared_bound"])+unpack(c["rounding_squared_bound"]),1)
        v={"prefix":[],"amplitude":"1/2","ratio":"1/2"}
        d=w.locate(v,4,2,1,c)
        self.assertTrue(w.verify_location(v,4,2,1,d))
        self.assertLess(unpack(d["error_squared"]),1)
        d["center"][0]=["123","1"]
        self.assertFalse(w.verify_location(v,4,2,1,d))
        self.assertEqual(len(list(islice(w.centers(4,2,1,c),7))),7)
        self.assertEqual(list(w.centers(0,2,1,w.compactness(0,2,1))),[[]])
        with self.assertRaises(ValueError):
            w.locate({"prefix":[3],"amplitude":0,"ratio":0},4,2,1,c)
        big=w.compactness(1,1,Q(1,10**50))
        self.assertGreater(big["dimension"],10**100)
        self.assertTrue(w.verify_compactness(1,1,Q(1,10**50),big))

    def test_weak_not_strong_and_lower_semicontinuity(self):
        limit={"prefix":[2],"amplitude":1,"ratio":"1/2"}
        test={"prefix":[-1,2],"amplitude":3,"ratio":"-1/2"}
        c=w.weak_modulus(limit,2,0,test,"1/10000")
        self.assertTrue(w.verify_weak_modulus(limit,2,0,test,"1/10000",c))
        self.assertEqual(c["sequence"]["status"],"weak_not_strong")
        for n in range(c["index"],c["index"]+10):
            self.assertLess(abs(2*_entry(*_vector(test),n)),Q(1,10000))
        q=w.norm_limit(limit,2,0)
        self.assertEqual(unpack(q["lower_semicontinuity_gap"]),4)
        self.assertEqual(unpack(q["sequence_norm_squared_limit"]),Q(28,3))
        self.assertTrue(w.verify_norm_limit(limit,2,0,q))
        s=w.norm_limit(limit,2,0,decaying=True)
        self.assertEqual(unpack(s["lower_semicontinuity_gap"]),0)
        self.assertEqual(s["sequence"]["status"],"strong_and_weak")
        self.assertFalse(w.verify_norm_limit(limit,2,0,s))
        self.assertEqual(w.weak_modulus(limit,0,0,test,1)["index"],0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            m.integral({"partition":[0,"1/2","1/2",1],"values":[0,0,0]})
        with self.assertRaises(ValueError):
            w.compactness(1,0,1)
        with self.assertRaises(ValueError):
            w.compactness(-1,1,1)
        with self.assertRaises(ValueError):
            m.lp_power({"partition":[0,1],"values":[1]},0)


if __name__=="__main__":
    unittest.main()
