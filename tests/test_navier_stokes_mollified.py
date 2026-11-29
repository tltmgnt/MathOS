import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_mollified as m
from mathos.research import navier_stokes_continuum as local


def shear(a=1,j=0,k=1):
    return [{"k":[i,0,0],"j":j,"u":[[0,0],[a,0],[0,0]]}
            for i in (-k,k)]


def cross():
    return shear()+[{"k":[0,i,0],"j":0,"u":[[1,0],[0,0],[0,0]]}
                    for i in (-2,2)]


def constant():
    return [{"k":[0,0,0],"j":0,"a":[1,0]}]


def cutoff():
    return constant()+[{"k":[i,2*i,0],"j":0,"a":[0,i]} for i in (-1,1)]


class MollifiedTests(unittest.TestCase):
    def test_smoothing_exact_and_mean(self):
        u=shear()+[{"k":[0,0,0],"j":0,"u":[[1,0],[0,0],[0,0]]}]
        c=m.smoothing(u,1,1)
        self.assertEqual(unpack(c["input_l2_squared"]),3)
        self.assertEqual(unpack(c["smoothed_l2_squared"]),Q(3,2))
        self.assertEqual(unpack(c["difference_l2_squared"]),Q(1,2))
        self.assertEqual(unpack(c["difference_squared_upper"]),2)
        self.assertTrue(m.verify_smoothing(u,1,1,1,json.loads(json.dumps(c))))
        c["advecting_velocity"]=[]
        self.assertFalse(m.verify_smoothing(u,1,1,1,c))
        c=m.smoothing(shear(),1,1,3)
        self.assertEqual(unpack(c["smoothed_l2_squared"]),Q(1,32))

    def test_regularized_pressure_and_global_balance(self):
        u=cross()
        c=m.certify(u,constant(),1,1,1,2)
        self.assertEqual(unpack(c["initial_energy"]),2)
        self.assertEqual(unpack(c["viscous_dissipation"]),10)
        self.assertEqual(unpack(c["resolved_work"]),10)
        self.assertEqual(unpack(c["discarded_work"]),0)
        self.assertEqual(unpack(c["advected_energy_flux"]),0)
        modes={tuple(row["k"]):unpack(row["a"][0]) for row in c["pressure"]}
        self.assertEqual(modes[(1,2,0)],Q(-7,25))
        self.assertEqual(c["scope"],"polynomial_candidate")
        self.assertGreater(unpack(c["ordinary_residual_difference_Hminus3_squared"]),0)
        self.assertTrue(m.verify(u,constant(),1,1,1,2,1,c))
        c["pressure"]=[]
        self.assertFalse(m.verify(u,constant(),1,1,1,2,1,c))

    def test_taylor_projected_coefficients_and_local_work(self):
        u=cross()+shear(1,k=2)
        v=m.taylor(u,1,"1/10",3,2)
        c=m.certify(v,cutoff(),1,"1/10","1/8",2)
        self.assertTrue(c["discarded_residual"])
        self.assertTrue(all(row["j"]>=3 for row in c["resolved_residual"]))
        self.assertLessEqual(unpack(c["discarded_work"])**2,
                             unpack(c["discarded_work_squared_upper"]))
        self.assertTrue(m.verify(v,cutoff(),1,"1/10","1/8",2,1,c))
        self.assertEqual(local._read(m.taylor(shear(),1,1,2,0)),{})

    def test_uniform_budgets_two_limits(self):
        u=cross()
        a=m.budget(u,1,1,1,constant(),2)
        b=m.budget(u,1,1,1,constant(),5)
        self.assertEqual(unpack(a["advector_sup_squared_bound"]),256)
        self.assertEqual(unpack(a["discarded_residual_squared_bound"]),512)
        self.assertEqual(unpack(a["weighted_velocity_tail_squared_bound"]),Q(4,9))
        self.assertEqual(unpack(b["local_defect_work_squared_bound"]),
                         unpack(a["local_defect_work_squared_bound"])/4)
        d=m.budget(u,1,"1/100",1,constant(),10**80)
        self.assertEqual(unpack(d["smoothing_difference_l2_squared_bound"]),Q(1,50))
        self.assertTrue(m.verify_budget(u,1,"1/100",1,constant(),10**80,1,d))
        d["local_defect_work_squared_bound"]=["0","1"]
        self.assertFalse(m.verify_budget(u,1,"1/100",1,constant(),10**80,1,d))

    def test_sparse_large_frequency_and_validation(self):
        u=shear(k=10**80)
        c=m.smoothing(u,Q(1,10**160),1)
        self.assertEqual(unpack(c["smoothed_l2_squared"]),Q(1,2))
        self.assertTrue(m.verify_smoothing(u,Q(1,10**160),1,1,c))
        self.assertEqual(m.certify([],constant(),1,1,1,0)["scope"],
                         "exact_regularized_Galerkin_polynomial")
        for e in (0,-1):
            with self.assertRaises(ValueError):
                m.smoothing([],e,1)
        with self.assertRaises(ValueError):
            m.smoothing([],1,1,0)
        with self.assertRaises(ValueError):
            m.certify(u,constant(),1,1,1,0)
        with self.assertRaises(ValueError):
            m.taylor([],1,1,-1,1)


if __name__=="__main__":
    unittest.main()
