import itertools
import json
import unittest
from fractions import Fraction
from math import gcd

from mathos.research.bsd_engine import (
    curve,invariants,point,add,multiply,scalar_certificate,verify_scalar,
    local_factor,verify_local,good_primes,coefficients,verify_coefficients,
    torsion_bound,verify_torsion_bound,nontorsion_certificate,verify_nontorsion,
)
from mathos.research.analytic_intervals import unpack


class BSDTests(unittest.TestCase):
    def test_invariants_and_rational_group(self):
        c=curve(0,-2)
        self.assertEqual(invariants(c)["discriminant"],-1728)
        self.assertEqual(unpack(invariants(c)["j"]),0)
        p=(3,5)
        q=(Fraction(129,100),Fraction(-383,1000))
        self.assertEqual(add(c,p,p),q)
        self.assertEqual(multiply(c,2,p),q)
        self.assertEqual(add(c,p,(3,-5)),None)
        self.assertEqual(multiply(c,-2,p),(q[0],-q[1]))
        self.assertEqual(add(c,multiply(c,3,p),multiply(c,4,p)),multiply(c,7,p))
        cert=scalar_certificate(c,-7,p)
        self.assertTrue(verify_scalar(c,-7,p,json.loads(json.dumps(cert))))
        cert["result"]=None
        self.assertFalse(verify_scalar(c,-7,p,cert))

    def test_local_point_oracle(self):
        for c in [curve(-1,0),curve(0,-2),curve(1,1)]:
            for p in itertools.islice(good_primes(c),8):
                cert=local_factor(c,p)
                expected=1+sum((y*y-x**3-c["a"]*x-c["b"])%p==0
                               for x in range(p) for y in range(p))
                self.assertEqual(cert["points"],expected)
                self.assertEqual(cert["trace"],p+1-expected)
                self.assertTrue(verify_local(c,p,cert))
                self.assertLessEqual(cert["trace"]**2,4*p)

    def test_good_coefficients(self):
        c=curve(0,-2)
        cert=coefficients(c,[[5,4],[7,2]])
        self.assertEqual(cert["locals"][0]["sequence"],[1,0,-5,0,25])
        self.assertEqual(cert["locals"][1]["sequence"],[1,1,-6])
        self.assertEqual(cert["coefficient"],-150)
        self.assertTrue(verify_coefficients(c,[[5,4],[7,2]],cert))
        cert["coefficient"]+=1
        self.assertFalse(verify_coefficients(c,[[5,4],[7,2]],cert))

    def test_rank_lower_witness(self):
        c=curve(0,-2)
        primes=[5,7,11]
        cert=nontorsion_certificate(c,(3,5),primes)
        self.assertEqual(cert["bound"]["divides"],6)
        self.assertEqual(cert["status"],"nontorsion")
        self.assertTrue(verify_nontorsion(c,(3,5),primes,cert))
        cert["bound"]["divides"]=1
        self.assertFalse(verify_nontorsion(c,(3,5),primes,cert))
        c=curve(-1,0)
        cert=nontorsion_certificate(c,(0,0),primes)
        self.assertEqual(cert["status"],"inconclusive")
        self.assertTrue(verify_nontorsion(c,(0,0),primes,cert))

    def test_larger_prime_and_exponent(self):
        c=curve(0,-2)
        cert=local_factor(c,1009)
        self.assertTrue(verify_local(c,1009,cert))
        coeff=coefficients(c,[[5,200]])
        self.assertEqual(coeff["coefficient"],5**100)
        self.assertTrue(verify_coefficients(c,[[5,200]],coeff))
        # Large scalar on a torsion point keeps arithmetic small.
        self.assertIsNone(multiply(curve(-1,0),2**1024,(0,0)))

    def test_rejections(self):
        c=curve(-1,0)
        with self.assertRaises(ValueError):
            curve(0,0)
        with self.assertRaises(ValueError):
            point(c,(0,1))
        with self.assertRaises(ValueError):
            point(c,(0.0,0))
        for p in [2,3,9]:
            with self.assertRaises(ValueError):
                local_factor(c,p)
        with self.assertRaises(ValueError):
            torsion_bound(c,[5,5])
        with self.assertRaises(ValueError):
            coefficients(c,[[5,1],[5,2]])
        cert=local_factor(c,5)
        cert["fiber_counts"][0]=3
        self.assertFalse(verify_local(c,5,cert))
        with self.assertRaises(ValueError):
            local_factor(curve(0,5),5)


if __name__=="__main__":
    unittest.main()
