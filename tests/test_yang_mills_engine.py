import json
import unittest
from fractions import Fraction

from mathos.research.yang_mills_engine import (
    identity,special_unitary,lie_element,commutator,action,verify_action,
    gauge_transform,gauge_certificate,verify_gauge,covariant_laplacian,
)
from mathos.research.finite_spectral_gap import (
    gap_certificate,verify_gap,lattice_gap,verify_lattice_gap,
)
from mathos.research.rational_cohomology import matrix
from mathos.research.analytic_intervals import unpack


I2=identity(2)
Z=(0,0)
R=(((0,1),Z),(Z,(0,-1)))
S=((Z,(1,0)),((-1,0),Z))
T=((("3/5",0),("4/5",0)),(("-4/5",0),("3/5",0)))
MINUS= (((-1,0),Z),(Z,(-1,0)))


class YangMillsTests(unittest.TestCase):
    def test_su2_and_su3(self):
        for u in (R,S,T,MINUS,I2):
            special_unitary(2,u)
        u3=[list(r)+[Z] for r in T]+[[Z,Z,(1,0)]]
        special_unitary(3,u3)
        with self.assertRaises(ValueError):
            special_unitary(2,(((1,0),Z),(Z,(-1,0))))
        with self.assertRaises(ValueError):
            special_unitary(2,(((2,0),Z),(Z,(1,0))))

    def test_lie_bracket(self):
        a=lie_element(2,R)
        b=lie_element(2,S)
        c=commutator(2,a,b)
        self.assertEqual(c,((Z,(0,2)),((0,2),Z)))
        self.assertEqual(commutator(2,a,a),((Z,Z),(Z,Z)))
        with self.assertRaises(ValueError):
            lie_element(2,I2)

    def test_wilson_and_nonabelian_gauge(self):
        shape=[1,1]
        links=[{"x":[0,0],"mu":0,"u":R},{"x":[0,0],"mu":1,"u":S}]
        c=action(2,shape,links)
        self.assertEqual(unpack(c["action"]),2)
        self.assertTrue(verify_action(2,shape,links,json.loads(json.dumps(c))))
        g=[{"x":[0,0],"g":T}]
        cert=gauge_certificate(2,shape,links,g)
        self.assertTrue(verify_gauge(2,shape,links,g,cert))
        self.assertEqual(cert["before"]["action"],cert["after"]["action"])
        cert["after"]["action"]=["0","1"]
        self.assertFalse(verify_gauge(2,shape,links,g,cert))

    def test_pure_gauge_in_four_dimensions(self):
        shape=[2,2,2,2]
        g=[{"x":[0,0,0,0],"g":R},{"x":[1,0,1,0],"g":S}]
        links=gauge_transform(2,shape,[],g)
        self.assertNotEqual(links,[])
        cert=action(2,shape,links)
        self.assertEqual(len(cert["plaquettes"]),96)
        self.assertEqual(unpack(cert["action"]),0)
        self.assertTrue(verify_action(2,shape,links,cert))
        with self.assertRaises(ValueError):
            action(2,shape,[{"x":[2,0,0,0],"mu":0,"u":R}])

    def test_general_finite_spectral_bound(self):
        H=matrix(2,2,[[1,-1],[-1,1]])
        c=gap_certificate(H,2)
        self.assertEqual(c["status"],"lower_bound")
        self.assertTrue(verify_gap(H,2,json.loads(json.dumps(c))))
        self.assertEqual(gap_certificate(H,"21/10")["status"],"inconclusive")
        self.assertFalse(verify_gap(H,1,c))
        c["ldl"]["D"][0]=["1","1"]
        self.assertFalse(verify_gap(H,2,c))
        self.assertEqual(gap_certificate(matrix(1,1,[[0]]),1)["status"],"no_positive_sector")
        self.assertEqual(gap_certificate(matrix(1,1,[[-1]]),1)["status"],"inconclusive")

    def test_lattice_gap_and_gauge_covariance(self):
        shape=[4]
        c=lattice_gap(2,shape,[],2)
        self.assertEqual(c["status"],"lower_bound")
        self.assertTrue(verify_lattice_gap(2,shape,[],2,c))
        self.assertEqual(lattice_gap(2,shape,[],"21/10")["status"],"inconclusive")
        changed=gauge_transform(2,shape,[],[{"x":[1],"g":T},{"x":[3],"g":R}])
        c2=lattice_gap(2,shape,changed,2)
        self.assertTrue(verify_lattice_gap(2,shape,changed,2,c2))
        self.assertFalse(verify_lattice_gap(2,shape,changed,2,c))
        # A nontrivial self-loop U=-I produces 4I, not a zero operator.
        h=covariant_laplacian(2,[1],[{"x":[0],"mu":0,"u":MINUS}])
        self.assertEqual(h,matrix(4,4,[[4 if i==j else 0 for j in range(4)] for i in range(4)]))
        self.assertTrue(verify_gap(h,4,gap_certificate(h,4)))

    def test_large_finite_model(self):
        c=action(3,[5,5,3,2],[])
        self.assertEqual(len(c["plaquettes"]),900)
        self.assertEqual(unpack(c["action"]),0)
        H=matrix(70,70,[[i+1 if i==j else 0 for j in range(70)] for i in range(70)])
        self.assertTrue(verify_gap(H,1,gap_certificate(H,1)))


if __name__=="__main__":
    unittest.main()
