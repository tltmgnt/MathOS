import itertools
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_polynomial_lyapunov as p


def term(powers,a=1):
    return {"powers":list(powers),"coefficient":str(a)}


def square(powers,w=1):
    return {"weight":str(w),"polynomial":[term(powers)]}


def shear(a=1,k=1,phase=False):
    return [{"k":[i*k,0,0],"j":0,
             "u":[[0,0],[0,str(i*Q(a))] if phase else [a,0],[0,0]]}
            for i in (-1,1)]


def mean(a=1):
    return [{"k":[0,0,0],"j":0,"u":[[a,0],[0,0],[0,0]]}]


class PolynomialLyapunovTests(unittest.TestCase):
    def test_sparse_polynomial_calculus(self):
        f=p.read([term((1000,0),2),term((0,1),-3)],2)
        g=p.derivative(f,0)
        self.assertEqual(g,{(999,0):2000})
        self.assertEqual(p.evaluate(g,[Q(1),Q(2)]),2000)
        self.assertEqual(p.power(f,0,2),{(0,0):1})
        with self.assertRaises(ValueError):
            p.read([term((1,)),term((1,),2)],1)

    def test_general_gram_and_refinement(self):
        # First verify (x^2-1)^2. Then search a different polynomial
        # whose zero-free-variable Gram is indefinite.
        f=[term((0,)),term((2,),-2),term((4,))]
        z=[[0],[1],[2]]
        G=[[1,0,-1],[0,0,0],[-1,0,1]]
        c=p.gram_certificate(f,1,z,G)
        self.assertEqual(c["status"],"sos_verified")
        self.assertTrue(p.verify_gram(f,1,z,G,json.loads(json.dumps(c))))
        self.assertEqual(p._sos_value(p._sos_read(p.gram_squares(f,1,z,G),1)),p.read(f,1))
        self.assertEqual(p.gram_certificate(f,1,z,[[1,0,0],[0,-2,0],[0,0,1]])["status"],"inconclusive")
        h=[term((0,)),term((2,),4),term((4,))]
        trace=list(p.gram_search(h,1,z))
        self.assertEqual(trace[0]["status"],"inconclusive")
        self.assertEqual(trace[-1]["status"],"sos_verified")
        self.assertTrue(p.verify_gram(h,1,z,[[unpack(x) for x in row] for row in trace[-1]["gram"]],trace[-1]))
        c["identity_residual"]=[term((0,))]
        self.assertFalse(p.verify_gram(f,1,z,G,c))
        self.assertEqual(next(p.gram_search(f,1,[[0]]))["status"],"coefficient_identity_impossible")

    def test_sublevel_certificate_with_nonzero_multiplier(self):
        b=[shear()]
        v=shear("1/2")
        V=[term((2,),2),term((4,),4)]
        P=[square((1,),2),square((2,),4)]
        S=[square((2,),20),square((3,),8)]
        T=[square((1,),2)]
        kwargs={"level":1,"multiplier":T}
        c=p.certify(b,v,1,V,P,S,**kwargs)
        self.assertEqual(c["status"],"lyapunov_verified")
        self.assertEqual(unpack(c["initial_value"]),Q(3,4))
        self.assertEqual(unpack(c["reference_integrated_Y0_squared_upper"]),Q(3,2))
        self.assertTrue(p.verify(b,v,1,V,P,S,c,**kwargs))
        self.assertEqual(p.certify(b,shear(),1,V,P,S,**kwargs)["status"],"inconclusive")
        self.assertEqual(p.certify(b,v,1,V,P,S,level=1,multiplier=[])["status"],"inconclusive")
        with self.assertRaises(ValueError):
            p.certify(b,v,1,V,[square((1,),-1)],S)

    def test_nonlinear_reference_polynomial_composition(self):
        b=[mean(),shear(),shear(phase=True)]
        v=mean(10**100)+shear("1/2")
        c=p.synthesize(b,v,1,0,3)
        self.assertEqual(c["status"],"lyapunov_verified")
        w=c["certificate"]
        self.assertEqual(w["degree"],6)
        self.assertEqual(unpack(w["initial_value"]),Q(5,8))
        self.assertEqual(unpack(w["reference_integrated_Y0_squared_upper"]),Q(5,8))
        self.assertTrue(any(sum(t["powers"])==2 for f in w["vector_field"] for t in f))
        self.assertTrue(p.verify_synthesis(b,v,1,0,3,1,json.loads(json.dumps(c))))
        w["decay_identity_residual"]=[term((0,0,0))]
        self.assertFalse(p.verify_synthesis(b,v,1,0,3,1,c))

    def test_global_perturbation_from_polynomial_budget(self):
        b=[shear()]
        v=shear("1/2")
        u=v+[{"k":[0,i*2,0],"j":0,"u":[["1/1048576",0],[0,0],[0,0]]} for i in (-1,1)]
        V=[term((2,),2),term((4,),4)]
        P=[square((1,),2),square((2,),4)]
        S=[square((2,),20),square((3,),8)]
        T=[square((1,),2)]
        kwargs={"level":1,"multiplier":T}
        c=p.perturbation(u,b,v,1,V,P,S,**kwargs)
        self.assertEqual(c["status"],"global_polynomial_perturbation")
        self.assertEqual(c["envelope"]["dyadic_exponent"],12)
        self.assertTrue(p.verify_perturbation(u,b,v,1,V,P,S,c,**kwargs))
        self.assertEqual(p.perturbation(u,b,v,1,V,P,[],**kwargs)["status"],"lyapunov_inconclusive")

    def test_counterexamples_are_separate_from_failed_proofs(self):
        b=[shear()]
        c=next(p.counterexamples(b,shear(),1,[term((2,),-1)]))
        self.assertEqual(c["status"],"negative_functional")
        self.assertLess(unpack(c["value"]),0)
        c=next(p.counterexamples(b,shear(),1,[]))
        self.assertEqual(c["status"],"decay_violation")
        self.assertLess(unpack(c["decay_gap"]),0)
        f=[term((2,),2)]
        c=p.certify(b,shear(),1,f,[],[],dissipation_rate=2)
        self.assertEqual(c["status"],"inconclusive")
        trace=list(itertools.islice(p.counterexamples(b,shear(),1,f,dissipation_rate=2),2))
        self.assertTrue(all(x["status"]=="unresolved" for x in trace))

    def test_uncapped_composition_and_zero_dimension(self):
        v=shear(1,10**80)
        c=p.synthesize([v],v,1,0,300)
        self.assertEqual(c["certificate"]["degree"],600)
        self.assertTrue(p.verify_synthesis([v],v,1,0,300,1,c))
        self.assertEqual(p.synthesize([],[],1,0,10)["status"],"lyapunov_verified")
        self.assertEqual([x["power"] for x in itertools.islice(p.discover([],[],1),6)],[1,2,1,3,2,1])
        with self.assertRaises(ValueError):
            p.synthesize([v],v,1,0,0)


if __name__=="__main__":
    unittest.main()
