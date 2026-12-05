import json
import unittest
from fractions import Fraction
from itertools import islice

from mathos.research.analytic_intervals import Grid,unpack
from mathos.research.riemann_engine import (
    enclose_zeta,verify_zeta,refine_zeta,prime_count,verify_prime_count,
)


def box(cert,key="zeta_box"):
    return tuple(tuple(unpack(x) for x in a) for a in cert[key])


def overlaps(a,b):
    return all(max(x[0],y[0])<=min(x[1],y[1]) for x,y in zip(a,b))


class AnalyticTests(unittest.TestCase):
    def test_exact_interval_primitives(self):
        g=Grid(60)
        def contains(interval,x):
            self.assertLessEqual(interval[0],x)
            self.assertGreaterEqual(interval[1],x)
        contains(g.mul(g.box(Fraction(-1,3)),g.box(Fraction(2,7))),Fraction(-2,21))
        contains(g.div(g.box(1),g.box(-3)),Fraction(-1,3))
        contains(g.log_int(1),0)
        contains(g.exp(g.box(0)),1)
        s,c=g.trig(g.box(0))
        contains(s,0)
        contains(c,1)
        # Independent decimal brackets for familiar elementary constants.
        for interval,lo,hi in [
            (g.log_int(2),"0.69314718055994530","0.69314718055994532"),
            (g.exp(g.box(1)),"2.71828182845904523","2.71828182845904525"),
            (g.trig(g.box(1))[0],"0.84147098480789650","0.84147098480789652"),
            (g.trig(g.box(1))[1],"0.54030230586813970","0.54030230586813973"),
        ]:
            self.assertGreaterEqual(interval[0],Fraction(lo))
            self.assertLessEqual(interval[1],Fraction(hi))

    def test_zeta_two_and_replay(self):
        cert=enclose_zeta(2,terms=64,bits=48,method="dirichlet")
        self.assertEqual(cert["status"],"nonzero_enclosed")
        a,b=box(cert)
        self.assertLess(a[0],Fraction("1.6449340668482264"))
        self.assertGreater(a[1],Fraction("1.6449340668482264"))
        self.assertEqual(b,(0,0))
        self.assertTrue(verify_zeta(2,0,json.loads(json.dumps(cert))))
        self.assertFalse(verify_zeta(3,0,cert))

    def test_complex_routes_and_conjugation(self):
        d=enclose_zeta(2,"3/2",terms=32,bits=48,method="dirichlet")
        e=enclose_zeta(2,"3/2",terms=32,bits=48)
        self.assertTrue(overlaps(box(d),box(e)))
        conjugate=enclose_zeta(2,"-3/2",terms=32,bits=48)
        a,b=box(e)
        self.assertTrue(overlaps((a,(-b[1],-b[0])),box(conjugate)))
        self.assertTrue(verify_zeta(2,"3/2",e))

    def test_critical_strip_and_denominator_guard(self):
        c=enclose_zeta("1/2",terms=32,bits=48)
        self.assertEqual(c["status"],"nonzero_enclosed")
        self.assertLess(box(c)[0][1],0)
        pole=enclose_zeta(1,terms=16,bits=48)
        self.assertEqual(pole["status"],"denominator_unresolved")
        self.assertIsNone(pole["zeta_box"])
        self.assertTrue(verify_zeta(1,0,pole))
        with self.assertRaises(ValueError):
            enclose_zeta("1/2",terms=8,method="dirichlet")
        with self.assertRaises(ValueError):
            enclose_zeta(0.5,terms=8)

    def test_refinement_and_tampering(self):
        rows=list(islice(refine_zeta(2,terms=4,bits=24,method="dirichlet"),3))
        self.assertEqual([r["terms"] for r in rows],[4,8,16])
        self.assertLess(unpack(rows[-1]["tail_bound"]),unpack(rows[0]["tail_bound"]))
        c=rows[-1]
        self.assertTrue(verify_zeta(2,0,c))
        c["tail_bound"]=["0","1"]
        self.assertFalse(verify_zeta(2,0,c))

    def test_prime_count(self):
        for n,count in [(0,0),(1,0),(2,1),(10,4),(100,25),(1000,168)]:
            c=prime_count(n)
            self.assertEqual(c["count"],count)
            self.assertTrue(verify_prime_count(n,c))
        c=prime_count(100)
        c["composites"][0]=[4,3]
        self.assertFalse(verify_prime_count(100,c))


if __name__=="__main__":
    unittest.main()
