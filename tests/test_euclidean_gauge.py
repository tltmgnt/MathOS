import itertools
import unittest
from fractions import Fraction
from mathos.research import euclidean_gaussian as eg
from mathos.research import z2_gauge_measure as zg
from mathos.research import euclidean_scaling as es
from mathos.research.analytic_intervals import unpack


class GaussianTests(unittest.TestCase):
    def test_wick_moments(self):
        for ts,expected in (([],1),([0],0),([0,2],Fraction(1,4)),
                            ([0,0,0,0],3),([0,0,1,1],Fraction(3,2))):
            c=eg.moment("1/2",ts)
            self.assertEqual(unpack(c["moment"]),expected)
            self.assertTrue(eg.verify_moment("1/2",ts,c))
        self.assertFalse(eg.verify_moment("1/2",[0,1],{"moment":["1","1"]}))

    def test_covariance_and_reflection(self):
        c=eg.covariance("2/3",[-2,0,0,3])
        self.assertTrue(eg.verify_covariance("2/3",[-2,0,0,3],c))
        ms=[[],[0],[1],[0,0],[2,2]]
        w=eg.reflection("1/2",ms)
        self.assertEqual(w["quotient_dimension"],3)
        self.assertTrue(eg.verify_reflection("1/2",ms,w))
        self.assertFalse(eg.verify_reflection("1/2",ms,dict(w,quotient_dimension=5)))
        with self.assertRaises(ValueError):
            eg.reflection("1/2",[[-1]])

    def test_decimation(self):
        ts=[-2,1,1,3]
        c=eg.decimate("3/4",5,ts)
        self.assertEqual(unpack(c["coarse_rate"]),Fraction(3,4)**5)
        self.assertTrue(eg.verify_decimation("3/4",5,ts,c))
        with self.assertRaises(ValueError):
            eg.decimate(1,2,ts)


class GaugeTests(unittest.TestCase):
    def test_independent_enumeration(self):
        # Two adjacent plaquettes, seven edges. Independently enumerate
        # the full original link probability space (not the tree model).
        r=Fraction(1,3)
        Z=W=pair=Fraction(0)
        for a,b,c,d,e,f,g in itertools.product((-1,1),repeat=7):
            p=a*b*c*d
            q=d*e*f*g
            w=(1+r*p)*(1+r*q)/128
            Z+=w
            W+=w*p
            pair+=w*p*q
        self.assertEqual(Z,1)
        self.assertEqual(W,r)
        self.assertEqual(pair,r*r)
        c=zg.wilson([2,1],r,[[[0,0],[1,0]]])
        self.assertEqual(unpack(c["expectation"]),pair)
        self.assertTrue(zg.verify_wilson([2,1],r,[[[0,0],[1,0]]],c))

    def test_boundary_cancellation(self):
        surfaces=[[[0,0],[1,0]],[[1,0],[2,0]]]
        c=zg.wilson([3,1],"1/2",surfaces)
        self.assertEqual(c["parity_area"],2)
        self.assertEqual(unpack(c["expectation"]),Fraction(1,4))
        self.assertEqual(len(c["boundaries"][0]),6)
        self.assertFalse(zg.verify_wilson([3,1],"1/2",surfaces,dict(c,parity_area=4)))
        with self.assertRaises(ValueError):
            zg.wilson([3,1],0,[[[0,0],[0,0]]])

    def test_gauge_reconstruction(self):
        P=[[1,-1],[-1,1]]
        G=[[1,-1,1],[-1,1,-1],[1,1,-1]]
        c=zg.configuration([2,2],"1/2",P,G)
        self.assertEqual(unpack(c["haar_density"]),Fraction(9,16))
        self.assertTrue(zg.verify_configuration([2,2],"1/2",P,G,c))
        self.assertTrue(zg.verify_measure([2,2],"1/2",c["measure"]))
        self.assertFalse(zg.verify_configuration([2,2],"1/2",P,G,dict(c,links=[])))

    def test_block_map(self):
        c=zg.block_spin("3/4",3)
        self.assertEqual(unpack(c["coarse_rate"]),Fraction(3,4)**9)
        self.assertTrue(zg.verify_block("3/4",3,c))
        self.assertEqual(unpack(zg.block_spin(0,2)["coarse_plus"]),Fraction(1,2))


class ScalingTests(unittest.TestCase):
    def test_gaussian_limit(self):
        ts=[0,1,1,2]
        c=es.gaussian_limit(1,"1/10",ts,32)
        d=es.gaussian_limit(1,"1/100",ts,32)
        self.assertEqual(unpack(c["moment_error_upper"]),10*unpack(d["moment_error_upper"]))
        self.assertTrue(es.verify_gaussian(1,"1/10",ts,32,c))
        self.assertEqual(list(map(unpack,c["gap_interval"])),[1,Fraction(10,9)])
        with self.assertRaises(ValueError):
            es.gaussian_limit(1,"1/10",["1/3"])

    def test_area_scaling(self):
        c=es.area_limit(2,"1/100",100,48)
        self.assertEqual(unpack(c["physical_area"]),1)
        self.assertEqual(unpack(c["error_upper"]),Fraction(1,50))
        self.assertTrue(es.verify_area(2,"1/100",100,48,c))
        self.assertFalse(es.verify_area(2,"1/100",100,48,dict(c,error_upper=["0","1"])))
        self.assertEqual(unpack(es.area_limit(2,"1/100",0)["wilson_expectation"]),1)

    def test_hermite_spectrum(self):
        c=es.hermite_spectrum(2,"1/4",3)
        self.assertEqual(unpack(c["omitted_transfer_norm"]),Fraction(1,16))
        self.assertEqual(unpack(c["modes"][-1]["continuum_energy"]),6)
        self.assertTrue(es.verify_hermite(2,"1/4",3,c))
        with self.assertRaises(ValueError):
            es.hermite_spectrum(2,"1/2",3)

    def test_overlay(self):
        from mathos.research import topological_gaps as tg
        c=tg.infrastructure_report()
        self.assertEqual(c["canonical_claim_promotions"],0)
        self.assertEqual(c["joint"]["status"],"BLOCKED")
        self.assertEqual(set(c["scoped_euclidean_gauge"]["track_relevance"]),set(tg.TRACKS))


if __name__=="__main__":
    unittest.main()
