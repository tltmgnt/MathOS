import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_localized as l
from mathos.research import navier_stokes_partial_regularity as pr
from mathos.research import navier_stokes_pressure_decay as d


def m(a,t=0,x=0,y=0,z=0):
    return {"powers":[t,x,y,z],"coefficient":a}


C=[0,0,0,0]


class PressureDecayTests(unittest.TestCase):
    def test_pressure_source_and_defect(self):
        u=[[m(1,x=1)],[m(-1,y=1)],[]]
        p=[m(-1,x=2),m(1,y=2),m(-1,z=2),m(10,t=1)]
        w=d.decompose(u,p,1)
        self.assertEqual(w["status"],"harmonic_remainder")
        self.assertEqual(w["poisson_source"],l.rows(l.const(-2),True))
        self.assertEqual(w["particular"],l.rows(l.read([m(-1,x=2)]),True))
        self.assertTrue(d.verify_decomposition(u,p,1,json.loads(json.dumps(w))))
        bad=d.decompose(u,[],1)
        self.assertEqual(bad["status"],"nonharmonic_remainder")
        self.assertEqual(bad["poisson_defect"],l.rows(l.const(2),True))
        w["remainder"]=[]
        self.assertFalse(d.verify_decomposition(u,p,1,w))

    def test_right_inverse_tangential_degree(self):
        source=l.read([m(2,t=3,x=2,y=20,z=12),m(-7,y=70)])
        p=d._particular(source)
        self.assertEqual(l.laplace(p),source)
        self.assertGreater(len(p),20)

    def test_nested_harmonic_pressure(self):
        u=[[],[],[]]
        p=[m(1,y=2),m(-1,z=2),m(500,t=3)]
        rho=Q(1,2)
        w=d.harmonic_decay(u,p,1,1,C,rho)
        self.assertEqual(unpack(w["spatial_coefficient_bound"]),2)
        self.assertEqual(unpack(w["mean_squared_oscillation"]),Q(8,45)*rho**4)
        self.assertTrue(d.verify_harmonic_decay(u,p,1,1,C,rho,w))
        v=d.harmonic_decay(u,p[:2],1,1,C,rho)
        self.assertEqual(v["mean_squared_oscillation"],w["mean_squared_oscillation"])
        with self.assertRaises(ValueError):
            d.harmonic_decay(u,[m(1,x=2)],1,1,C,rho)

    def test_interior_energy_includes_residual(self):
        u=[[m(1,t=1)],[],[]]
        p=[m(-1,x=1)]
        w=d.interior_energy(u,p,1,1,C,64)
        self.assertEqual(unpack(w["residual_L2_moment"]),0)
        self.assertEqual(unpack(w["residual_work_upper"]),0)
        self.assertTrue(d.verify_interior_energy(u,p,1,1,C,64,w))
        inner=pr.quantities(u,p,1,"1/2",C,64)
        self.assertLessEqual(unpack(inner["A_upper"]),unpack(w["inner_A_upper"]))
        self.assertLessEqual(unpack(inner["E_upper"]),unpack(w["inner_E_upper"]))
        bad=d.interior_energy(u,[],1,1,C,64)
        self.assertEqual(unpack(bad["residual_L2_moment"]),8)
        self.assertGreater(unpack(bad["residual_work_upper"]),0)
        bad["residual_work_upper"]=["0","1"]
        self.assertFalse(d.verify_interior_energy(u,[],1,1,C,64,bad))

    def test_symbolic_decay_and_uniform_oscillation(self):
        w=d.iteration(2,"1/8",3,2,2,10**80)
        self.assertEqual(unpack(w["envelope_constant"]),26)
        self.assertEqual(unpack(w["holder_exponent"]),Q(1,2))
        self.assertEqual(w["excess_dyadic_exponent"],2*10**80)
        self.assertTrue(d.verify_iteration(2,"1/8",3,2,2,10**80,w))
        self.assertEqual(d.iteration(2,"1/4",3,2,2,10)["status"],"inconclusive")
        u=[[m(3,t=1,y=2)],[],[]]
        p=[m(1,x=1),m(100,t=2)]
        w=d.polynomial_campanato(u,p,1,1,C)
        self.assertEqual(unpack(w["velocity_oscillation_factor"]),15)
        self.assertEqual(unpack(w["pressure_oscillation_factor"]),2)
        self.assertEqual(unpack(w["velocity_mean_squared_factor"]),225)
        self.assertTrue(d.verify_polynomial_campanato(u,p,1,1,C,w))
        with self.assertRaises(ValueError):
            d.iteration(0,0,0,1,2,1)
        with self.assertRaises(ValueError):
            d.harmonic_decay(u,p,1,1,C,0)


if __name__=="__main__":
    unittest.main()
