import copy
import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import nonlinear_heat as heat, elliptic_variational as elliptic


def row(k,*coefficients):
    return {"k":k,"coefficients":list(coefficients)}


class NonlinearPDETests(unittest.TestCase):
    def test_constant_solution_and_strict_contraction(self):
        initial=[row(0,1)]
        v=heat.taylor(initial,1,2)
        self.assertEqual(v,[row(0,"1","1","1")])
        c=heat.certify(initial,v,1,"1/8","1/16")
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertTrue(heat.verify(initial,v,1,"1/8","1/16",0,json.loads(json.dumps(c))))
        self.assertEqual(c["residual"],[row(0,["0","1"],["0","1"],["-3","1"],["-2","1"],["-1","1"])])
        self.assertLessEqual(unpack(c["ball_image_bound"]),Q(1,16))
        self.assertLess(unpack(c["contraction_factor"]),1)
        self.assertLessEqual(abs(Q(8,7)-Q(73,64)),Q(1,16))
        t=Q(1,8)
        self.assertEqual(unpack(heat.weak_residual(initial,v,1,t,[row(0,1)])),
                         -t**3-t**4/2-t**5/5)
        bad=copy.deepcopy(c)
        bad["residual"]=[]
        self.assertFalse(heat.verify(initial,v,1,"1/8","1/16",0,bad))
        self.assertFalse(heat.verify(initial,v,1,"1/8","1/16",1,c))

    def test_full_nonlinear_residual_and_weighted_space(self):
        initial=[row(-1,"1/10"),row(1,"1/10")]
        v=heat.taylor(initial,1,1)
        self.assertEqual({r["k"] for r in v},{-2,-1,0,1,2})
        c=heat.certify(initial,v,1,"1/100","1/10",2)
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertTrue(heat.verify(initial,v,1,"1/100","1/10",2,c))
        self.assertIn(4,{r["k"] for r in c["residual"]})
        self.assertIn(-4,{r["k"] for r in c["residual"]})
        low=heat.certify(initial,v,1,"1/100","1/10",0)
        self.assertGreater(unpack(c["residual_bound"]),unpack(low["residual_bound"]))
        self.assertEqual(heat.certify(initial,v,1,10,1,2)["status"],"inconclusive")

    def test_initial_mismatch_and_input_validation(self):
        c=heat.certify([row(0,1)],[],1,"1/10","1/2")
        self.assertEqual(c["status"],"inconclusive")
        self.assertEqual(unpack(c["initial_error"]),1)
        with self.assertRaises(ValueError):
            heat.taylor([row(1,1)],1,2)
        with self.assertRaises(ValueError):
            heat.certify([],[],0,1,1)
        with self.assertRaises(ValueError):
            heat.certify([],[],1,1,1,-1)
        with self.assertRaises(ValueError):
            heat.taylor([row(0,1,2)],1,2)

    def test_open_polynomial_degree_and_frequency(self):
        u=[row(0,"1/100")]
        v=heat.taylor(u,1,70)
        self.assertEqual(len(v[0]["coefficients"]),71)
        c=heat.certify(u,v,1,"1/10","1/1000")
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertTrue(heat.verify(u,v,1,"1/10","1/1000",0,c))
        k=10**8
        u=[row(-k,1),row(k,1)]
        c=heat.certify(u,u,1,Q(1,10**20),1,0)
        self.assertEqual(c["status"],"local_mild_solution")
        self.assertIn(2*k,{r["k"] for r in c["residual"]})

    def test_elliptic_energy_and_coercivity(self):
        f=[row(-1,3),row(0,2),row(1,3)]
        c=elliptic.certify(f,[],1,2)
        self.assertEqual(c["status"],"unique_variational_minimizer")
        self.assertTrue(elliptic.verify(f,[],1,2,json.loads(json.dumps(c))))
        self.assertEqual(unpack(c["residual_l2_squared"]),22)
        self.assertEqual(unpack(c["l2_error_squared"]),3)
        self.assertEqual(unpack(c["gradient_error_squared"]),2)
        self.assertEqual(unpack(c["energy_error_squared"]),8)
        self.assertEqual(unpack(c["energy_gap"]),4)
        self.assertEqual(unpack(c["functional_minimum"]),-4)
        self.assertEqual(unpack(c["h1_error_squared_bound"]),8)
        sol=[row(-1,1),row(0,1),row(1,1)]
        e=elliptic.certify(f,sol,1,2)
        self.assertEqual(e["residual"],[])
        self.assertEqual(unpack(e["energy_gap"]),0)
        self.assertEqual(e["functional_at_approximation"],c["functional_minimum"])
        c["energy_gap"]=["0","1"]
        self.assertFalse(elliptic.verify(f,[],1,2,c))
        with self.assertRaises(ValueError):
            elliptic.certify(f,[],1,0)


if __name__=="__main__":
    unittest.main()
