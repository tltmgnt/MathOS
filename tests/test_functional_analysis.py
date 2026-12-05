import copy
import json
import unittest
from fractions import Fraction as Q
from itertools import islice

from mathos.research.analytic_intervals import unpack
from mathos.research.rational_cohomology import matrix
from mathos.research.hilbert_operators import (
    norm_certificate,verify_norm,contraction,verify_contraction,iterates,
)
from mathos.research.infinite_hilbert import (
    norm_squared,inner_product,projection,verify_projection,tail_modulus,
    verify_tail_modulus,diagonal_certificate,verify_diagonal,diagonal_apply,
    fixed_point,verify_fixed_point,fourier_energy,verify_fourier_energy,
)


class HilbertTests(unittest.TestCase):
    def test_norm_and_psd_replay(self):
        A=matrix(2,2,[[Q(3,10),Q(-4,10)],[Q(4,10),Q(3,10)]])
        c=norm_certificate(A,"1/2")
        self.assertEqual(c["status"],"bounded")
        self.assertTrue(verify_norm(A,"1/2",json.loads(json.dumps(c))))
        self.assertFalse(verify_norm(A,"2/5",c))
        self.assertEqual(norm_certificate(A,"2/5")["status"],"inconclusive")
        bad=copy.deepcopy(c)
        bad["ldl"]["D"][0]=["-1","1"]
        self.assertFalse(verify_norm(A,"1/2",bad))
        B=matrix(1,2,[[3,4]])
        self.assertTrue(verify_norm(B,5,norm_certificate(B,5)))
        self.assertEqual(norm_certificate(B,4)["status"],"inconclusive")

    def test_affine_contraction(self):
        A=matrix(2,2,[["1/2",0],[0,"1/3"]])
        b=[1,2]
        x=[0,0]
        c=contraction(A,b,x,"1/2")
        self.assertTrue(verify_contraction(A,b,x,"1/2",c))
        self.assertEqual(unpack(c["distance_squared_bound"]),20)
        for event in iterates(A,b,x,"1/2",steps=12):
            y=list(map(unpack,event["point"]))
            error=(y[0]-2)**2+(y[1]-3)**2
            self.assertLessEqual(error,unpack(event["distance_squared_bound"]))
        self.assertEqual(len(list(islice(iterates(A,b,x,"1/2"),40))),40)
        self.assertFalse(verify_contraction(A,b,[0,1],"1/2",c))
        self.assertEqual(contraction(A,b,[2,3],"1/2")["residual_squared"],["0","1"])
        with self.assertRaises(ValueError):
            contraction(A,b,x,1)

    def test_infinite_inner_product_and_projection(self):
        v={"prefix":[2,-1],"amplitude":1,"ratio":"-1/2"}
        w={"prefix":[],"amplitude":1,"ratio":"1/2"}
        self.assertEqual(norm_squared(v),Q(19,3))
        self.assertEqual(inner_product(v,w),Q(17,10))
        self.assertEqual(inner_product(v,v),norm_squared(v))
        self.assertEqual(inner_product(v,w),inner_product(w,v))
        for n in (0,1,2,3,30):
            c=projection(v,n)
            self.assertTrue(verify_projection(v,n,c))
            self.assertEqual(unpack(c["energy"])+unpack(c["tail_energy"]),Q(19,3))
        c=tail_modulus(v,Q(1,10**100))
        self.assertGreater(c["terms"],300)
        self.assertTrue(verify_tail_modulus(v,Q(1,10**100),c))
        self.assertLess(unpack(c["tail_energy"]),Q(1,10**200))
        self.assertGreaterEqual(unpack(projection(v,c["terms"]-1)["tail_energy"]),Q(1,10**200))

    def test_diagonal_spectrum_and_fixed_point(self):
        d={"prefix":[0,"-1/4","1/2"],"tail":"1/3"}
        b={"prefix":[1],"amplitude":2,"ratio":"1/2"}
        c=diagonal_certificate(d)
        self.assertEqual(unpack(c["norm"]),Q(1,2))
        self.assertEqual(unpack(c["absolute_gap"]),Q(1,4))
        self.assertFalse(c["positive_semidefinite"])
        self.assertTrue(verify_diagonal(d,c))
        self.assertEqual(list(map(unpack,c["spectrum"])),[Q(-1,4),0,Q(1,3),Q(1,2)])
        f=fixed_point(d,b)
        self.assertTrue(verify_fixed_point(d,b,f))
        sol=f["solution"]
        x={"prefix":list(map(unpack,sol["prefix"])),"amplitude":unpack(sol["amplitude"]),
           "ratio":unpack(sol["ratio"])}
        dx=diagonal_apply(d,x)
        self.assertEqual(x["prefix"],[Q(1),Q(8,5),Q(2)])
        self.assertEqual(x["amplitude"],Q(3,4))
        self.assertEqual(x["amplitude"]-dx["amplitude"],Q(1,2))
        self.assertEqual(unpack(f["solution_norm_squared"]),norm_squared(x))
        f["solution"]["amplitude"]=["0","1"]
        self.assertFalse(verify_fixed_point(d,b,f))
        with self.assertRaises(ValueError):
            fixed_point({"prefix":[],"tail":1},b)

    def test_weighted_fourier_energy(self):
        v={"prefix":[],"amplitude":1,"ratio":"1/2"}
        for order,expected in [(0,Q(4,3)),(1,Q(16,9)),(2,Q(80,27))]:
            c=fourier_energy(v,order)
            self.assertEqual(unpack(c["energy"]),expected)
            self.assertTrue(verify_fourier_energy(v,order,json.loads(json.dumps(c))))
        c=fourier_energy(v,50)
        self.assertTrue(verify_fourier_energy(v,50,c))
        self.assertEqual(len(c["moments"]),51)
        c["moments"][0]=["1","1"]
        self.assertFalse(verify_fourier_energy(v,50,c))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            norm_squared({"prefix":[],"amplitude":1,"ratio":1})
        with self.assertRaises(ValueError):
            diagonal_certificate({"prefix":[0.1],"tail":0})
        with self.assertRaises(ValueError):
            norm_certificate(matrix(1,1,[[0]]),-1)


if __name__=="__main__":
    unittest.main()
