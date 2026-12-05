import json
import unittest
from fractions import Fraction as Q

from mathos.research.analytic_intervals import unpack
from mathos.research import navier_stokes_suitable_energy as s


def shear(a=1,j=0,k=1):
    return [{"k":[i,0,0],"j":j,"u":[[0,0],[a,0],[0,0]]} for i in (-k,k)]


def constant(a=1,j=0):
    return [{"k":[0,0,0],"j":j,"a":[a,0]}]


def cutoff():
    return constant()+[{"k":[i,2*i,0],"j":0,"a":[0,i]} for i in (-1,1)]


def cross(a=1):
    return shear(a)+[
        {"k":[0,i,0],"j":0,"u":[[a,0],[0,0],[0,0]]} for i in (-2,2)]


class SuitableEnergyTests(unittest.TestCase):
    def test_global_weight_and_nonzero_residual(self):
        u=shear()
        c=s.local_energy(u,constant(),1,1,1)
        self.assertEqual(unpack(c["initial_weighted_energy"]),1)
        self.assertEqual(unpack(c["final_weighted_energy"]),1)
        self.assertEqual(unpack(c["weighted_viscous_dissipation"]),2)
        self.assertEqual(unpack(c["linear_cutoff_work"]),0)
        self.assertEqual(unpack(c["pressure_cubic_flux"]),0)
        self.assertEqual(unpack(c["residual_work"]),2)
        self.assertEqual(c["galerkin"]["scope"],"candidate_not_exact_galerkin")
        self.assertTrue(s.verify_local_energy(u,constant(),1,1,1,json.loads(json.dumps(c))))
        c["residual_work"]=["0","1"]
        self.assertFalse(s.verify_local_energy(u,constant(),1,1,1,c))

    def test_local_time_cutoff_and_leakage(self):
        u=shear(1,0,2)+[
            {"k":[i,2*i,0],"j":0,"u":[[2,0],[-1,0],[0,0]]} for i in (-1,1)]
        chi=cutoff()+constant(1,1)
        c=s.local_energy(u,chi,1,1,2)
        g=c["galerkin"]
        self.assertTrue(g["discarded_residual"])
        self.assertTrue(g["resolved_residual"])
        self.assertEqual(unpack(g["resolved_work"])+unpack(g["discarded_work"]),
                         unpack(c["residual_work"]))
        self.assertLessEqual(unpack(g["discarded_work"])**2,
                             unpack(g["discarded_work_squared_upper"]))
        self.assertGreater(unpack(g["high_weighted_velocity_l2_squared"]),0)
        self.assertTrue(s.verify_local_energy(u,chi,1,1,2,c))
        g=s.local_energy(u,constant(),1,1,2)["galerkin"]
        self.assertEqual(unpack(g["discarded_work"]),0)
        self.assertEqual(unpack(g["discarded_work_squared_upper"]),0)
        with self.assertRaises(ValueError):
            s.local_energy(u,chi,1,1,1)

    def test_dual_dissipation(self):
        u=shear(2)
        z=shear(1)
        c=s.dissipation_minorant(u,z,constant(),1)
        self.assertEqual(unpack(c["weighted_gradient_squared"]),8)
        self.assertEqual(unpack(c["cross_pairing"]),4)
        self.assertEqual(unpack(c["test_gradient_squared"]),2)
        self.assertEqual(unpack(c["dual_lower_bound"]),6)
        self.assertEqual(unpack(c["nonnegative_gap"]),2)
        self.assertTrue(s.verify_minorant(u,z,constant(),1,c))
        c=s.dissipation_minorant(u,u,cutoff(),1)
        self.assertEqual(unpack(c["nonnegative_gap"]),0)
        self.assertEqual(c["dual_lower_bound"],c["weighted_gradient_squared"])
        c["nonnegative_gap"]=["1","1"]
        self.assertFalse(s.verify_minorant(u,u,cutoff(),1,c))

    def test_interpolation_and_precision(self):
        c=s.cubic_interpolation(Q(1,4096),1,64)
        self.assertEqual(unpack(c["difference_l3_integral_upper"]),1)
        self.assertTrue(s.verify_interpolation(Q(1,4096),1,64,c))
        d=s.cubic_interpolation(Q(1,10**320),1,500)
        self.assertLess(unpack(d["difference_l3_integral_upper"]),Q(1,10**78))
        self.assertEqual(unpack(s.cubic_interpolation(0,100)["difference_l3_integral_upper"]),0)
        c["difference_l3_integral_upper"]=["0","1"]
        self.assertFalse(s.verify_interpolation(Q(1,4096),1,64,c))
        with self.assertRaises(ValueError):
            s.cubic_interpolation(-1,1)

    def test_flux_stability_and_zero_difference(self):
        u=cross()+shear(1,1)
        v=cross("1/2")
        chi=cutoff()
        c=s.flux_stability(u,v,chi,1,100)
        self.assertGreater(unpack(c["first_l4_integral"]),0)
        self.assertGreater(unpack(c["pressure_flux_error_upper"]),0)
        self.assertLessEqual(abs(unpack(c["pressure_flux_difference"])),
                             unpack(c["pressure_flux_error_upper"]))
        self.assertTrue(s.verify_flux_stability(u,v,chi,1,100,json.loads(json.dumps(c))))
        z=s.flux_stability(u,u,chi,1)
        for k in ("cubic_flux_difference","cubic_flux_error_upper",
                  "pressure_flux_difference","pressure_flux_error_upper"):
            self.assertEqual(unpack(z[k]),0)
        c["pressure_flux_error_upper"]=["0","1"]
        self.assertFalse(s.verify_flux_stability(u,v,chi,1,100,c))

    def test_large_sparse_modes_and_invalid(self):
        u=shear(1,0,10**80)
        c=s.local_energy(u,constant(),1,1,10**80)
        self.assertEqual(unpack(c["weighted_viscous_dissipation"]),2*10**160)
        self.assertTrue(s.verify_local_energy(u,constant(),1,1,10**80,c))
        self.assertEqual(unpack(s.local_energy([],[],1,1)["balance_defect"]),0)
        with self.assertRaises(ValueError):
            s.local_energy([],constant(),0,1)
        with self.assertRaises(ValueError):
            s.local_energy([], [{"k":[1,0,0],"j":0,"a":[1,0]}],1,1)
        with self.assertRaises(ValueError):
            s.flux_stability([],[],[],1,0)


if __name__=="__main__":
    unittest.main()
