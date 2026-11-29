import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_weak_compactness as w


def shear(a=1,j=0,k=1):
    return [{"k":[i,0,0],"j":j,"u":[[0,0],[a,0],[0,0]]} for i in (-k,k)]


def cross(a=1):
    return shear(a)+[{"k":[0,k,0],"j":0,"u":[[a,0],[0,0],[0,0]]}
                      for k in (-2,2)]


class WeakCompactnessTests(unittest.TestCase):
    def test_field_bounds_exact_time_integration(self):
        v=shear()+shear(2,1)
        c=w.field_bounds(v,1)
        self.assertEqual(unpack(c["sup_l2_squared"]),18)
        self.assertEqual(unpack(c["integrated_l2_squared"]),Q(26,3))
        self.assertEqual(unpack(c["integrated_gradient_squared"]),Q(26,3))
        self.assertEqual(unpack(c["integrated_time_derivative_Hminus3_squared"]),1)
        self.assertTrue(w.verify_field_bounds(v,1,json.loads(json.dumps(c))))
        c["integrated_l2_squared"]=["0","1"]
        self.assertFalse(w.verify_field_bounds(v,1,c))

    def test_galerkin_uniform_budget(self):
        u=shear()
        c=w.galerkin_budget(u,1,2)
        self.assertEqual(unpack(c["sup_l2_squared"]),2)
        self.assertEqual(unpack(c["integrated_gradient_squared"]),1)
        self.assertEqual(unpack(c["integrated_time_derivative_Hminus3_squared"]),1032)
        self.assertTrue(w.verify_galerkin_budget(u,1,2,c))
        q=w.galerkin_compactness(u,1,2,Q(1,10**80))
        self.assertGreater(q["projection"]["real_dimension_upper"],10**240)
        self.assertLess(unpack(q["projection"]["total_error_squared"]),Q(1,10**160))
        self.assertTrue(w.verify_galerkin_compactness(u,1,2,Q(1,10**80),q))
        q["projection"]["cutoff"]=0
        self.assertFalse(w.verify_galerkin_compactness(u,1,2,Q(1,10**80),q))

    def test_projection_cell(self):
        v=shear(1,1)+shear(2,0,10**80)
        c=w.project_cell(v,1,1,2,1)
        self.assertEqual(list(map(unpack,c["interval"])),[Q(1,2),Q(1)])
        self.assertEqual(unpack(c["average"][0]["u"][1][0]),Q(3,4))
        self.assertEqual(unpack(c["projected_squared"]),Q(9,16))
        self.assertEqual(unpack(c["error_squared"]),Q(193,48))
        self.assertTrue(w.verify_cell(v,1,1,2,1,c))
        d=w.project_cell(v,1,10**80,2,1)
        self.assertEqual(unpack(d["error_squared"]),Q(1,48))
        self.assertEqual(w.project_cell([],1,0,10**80,10**80-1)["average"],[])
        with self.assertRaises(ValueError):
            w.project_cell(v,1,1,2,2)

    def test_pressure_stability(self):
        u=cross()
        v=cross("1/2")
        c=w.nonlinear_stability(u,v,1)
        self.assertEqual(unpack(c["velocity_l2_difference_squared"]),1)
        self.assertEqual(unpack(c["uniform_energy_bound"]),4)
        self.assertEqual(unpack(c["tensor_spacetime_l1_upper"]),3)
        self.assertEqual(unpack(c["pressure_Hminus2_l2_squared"]),Q(1,25))
        self.assertTrue(w.verify_stability(u,v,1,64,json.loads(json.dumps(c))))
        self.assertEqual(unpack(w.nonlinear_stability(u,u,1)["pressure_Hminus2_l2_squared"]),0)
        c["pressure_difference"]=[]
        self.assertFalse(w.verify_stability(u,v,1,64,c))

    def test_weak_momentum_residual(self):
        u=shear()
        test=shear(1,1)+shear(-1,2)
        c=w.weak_residual(u,test,1,1)
        self.assertEqual(unpack(c["time_term"]),0)
        self.assertEqual(unpack(c["nonlinear_term"]),0)
        self.assertEqual(unpack(c["diffusion_term"]),Q(1,3))
        self.assertEqual(unpack(c["residual_pairing"]),Q(1,3))
        self.assertTrue(w.verify_weak_residual(u,test,1,1,c))
        c["residual_pairing"]=["0","1"]
        self.assertFalse(w.verify_weak_residual(u,test,1,1,c))
        with self.assertRaises(ValueError):
            w.weak_residual(u,u,1,1)

    def test_zero_and_invalid_budgets(self):
        c=w.compactness(1,0,0,0,1)
        self.assertEqual(c["cutoff"],0)
        self.assertEqual(c["time_cells"],1)
        self.assertTrue(w.verify_compactness(1,0,0,0,1,c))
        with self.assertRaises(ValueError):
            w.compactness(1,0,-1,0,1)
        with self.assertRaises(ValueError):
            w.galerkin_budget([],0,1)
        with self.assertRaises(ValueError):
            w.nonlinear_stability([],[],1,0)


if __name__=="__main__":
    unittest.main()
